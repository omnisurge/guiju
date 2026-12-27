"""标准编号：归一化与角色判定。

这是全仓最容易出错、后果最严重的逻辑。实测（2026-10-30）四个公告页同日出现
新旧两个编号：JGJ 147-2016/2004、CJ/T 133-2012/2007、GB/T 50362-2022/2005；
局部修订公告原文写「标准编号修改为 JGJ/T450-2018」。

若不分角色，取"第一个"就有一半概率引用**已被代替的版本** —— 在监理文书里这是
事故，不是 bug。因此本模块的契约是：**没有原文证据，就不给出 primary**。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .._compat import StrEnum

#: 长前缀必须排在短前缀前面，否则 GB/T 会被 GB 抢先匹配
_CODE_RE = re.compile(
    r"(GB/T|GB|JGJ/T|JGJ|CJJ/T|CJJ|CJ/T|DG/TJ|DGJ|DB\d{2}/T|T/CECS)"
    # 序号段允许再带一段年份：DG/TJ08-2007-2026 这类「年版」编号，单位号是 08-2007。
    # 1 位序号也存在（实测 CJJ 1-1990），别为"多半两位"漏判。
    r"\s*(\d{1,6}(?:-\d{4})?)\s*[-—–－]\s*(\d{4})"
)
_SENTENCE = re.compile(r"[。；;\n]+")
#: 逗号也是子句边界：「批准发布X，原Y同时废止」若不按子句切，"同时废止"会溅到 X 上
_CLAUSE = re.compile(r"[，,：:；;。\n]+")
_TAG = re.compile(r"<[^>]+>")

#: 「编号被改写」的措辞（局部修订公告的典型句式）
_REVISION_WORDS = ("修改为", "修订为", "编号改为", "编号修改为")
#: 「这个编号被撤销」的措辞（动词在编号之后 → 该编号是旧版）
_VOID_WORDS = ("废止", "作废", "取消")
#: 「代替/替代」的宾语是旧版：「X代替Y」→ X 新、Y 旧；「本标准代替Y」→ Y 旧
_REPLACE_WORDS = ("代替", "替代")
#: 「这个编号已被替代」的措辞
_SUPERSEDE_WORDS = _REPLACE_WORDS + _VOID_WORDS
#: 「这个编号是本次发布的」的措辞
_PUBLISH_WORDS = ("发布", "批准发布", "批准", "印发", "施行", "实施")

_EVIDENCE_MAX = 100


class Role(StrEnum):
    PRIMARY = "primary"                    # 本次公告发布/生效的那个版本
    TARGET_OF_REVISION = "target_of_revision"  # 局部修订后改写的新编号
    SUPERSEDED_REF = "superseded_ref"      # 被代替/废止的旧编号
    WEAK_PRIMARY = "weak_primary"          # 弱证据指向的新版（泛动词/纯名称命中）：可兜底，不作数
    MENTIONED = "mentioned"                # 提到了但判不出身份


class Confidence(StrEnum):
    PARSED = "parsed"        # 规则明确命中
    AMBIGUOUS = "ambiguous"  # 有多个候选且无决定性证据 —— 必须让人选
    NONE = "none"            # 正文里根本没有编号


@dataclass(frozen=True)
class Mention:
    code_key: str
    code_display: str
    role: Role
    evidence: str


@dataclass(frozen=True)
class Codes:
    mentions: tuple[Mention, ...] = ()
    primary_key: str | None = None
    primary_display: str | None = None
    confidence: Confidence = Confidence.NONE
    # 多书公告中未能独立定版的编号，不继承本次选书的置信度。
    ambiguous_keys: frozenset[str] = frozenset()

    @property
    def superseded(self) -> tuple[Mention, ...]:
        return tuple(m for m in self.mentions if m.role is Role.SUPERSEDED_REF)

    @property
    def candidates(self) -> list[dict]:
        return [
            {"code": m.code_display, "key": m.code_key, "role": m.role.value, "evidence": m.evidence}
            for m in self.mentions
        ]


def html_to_text(html: str) -> str:
    """把详情页压成纯文本；只保留句子结构，供角色判定使用。"""
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", html)
    text = _TAG.sub(" ", text)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&")
    return re.sub(r"[ \t\u3000]+", " ", text)


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENTENCE.split(text) if s.strip()]


def normalize_key(user_input: str) -> str:
    """用户输入 → 归一化 key：GB 55037-2022 / gb55037－2022 → GB55037-2022。"""
    s = user_input.strip().upper().replace("－", "-").replace("—", "-").replace("–", "-")
    return re.sub(r"\s+", "", s)


def _make_display(prefix: str, num: str, year: str) -> str:
    return f"{prefix.upper()} {num}-{year}"


def _evidence_of(sentence: str) -> str:
    s = sentence.strip()
    return s if len(s) <= _EVIDENCE_MAX else s[:100] + "…"


def classify(text: str, doc_name: str | None = None) -> Codes:
    """从详情页正文判定编号及其角色。

    判定优先级：
      1. 「编号修改为 X」 → X = target_of_revision，可直接作为 primary
      2. 「发布《…》… X」 → primary
      3. 只有一个编号 → primary（parsed）
      4. 多个编号无决定性证据 → 取年份最新者，但 confidence=ambiguous，禁止据此写引用
      5. 泛动词跨子句 / 纯 doc_name 命中 → weak_primary：只当兜底，不当作决定性证据
    """
    if "<" in text:  # 容错：允许直接传详情页 HTML
        text = html_to_text(text)
    sentences = split_sentences(text)
    if not sentences:
        return Codes()

    seen: dict[str, Mention] = {}
    _ROLE_RANK = {
        Role.TARGET_OF_REVISION: 5,
        Role.PRIMARY: 4,
        Role.SUPERSEDED_REF: 3,
        Role.WEAK_PRIMARY: 2,
        Role.MENTIONED: 1,
    }

    for sentence in sentences:
        hits = list(_CODE_RE.finditer(sentence))
        if not hits:
            continue
        for hit in hits:
            display = _make_display(hit.group(1), hit.group(2), hit.group(3))
            key = normalize_key(display)
            role = _role_for(sentence, hit.start(), doc_name)
            prior = seen.get(key)
            if prior is None or _ROLE_RANK[role] > _ROLE_RANK[prior.role]:
                seen[key] = Mention(key, display, role, _evidence_of(sentence))

    if not seen:
        return Codes()

    primary, decisive = _choose_primary(tuple(seen.values()))
    mentions = tuple(
        sorted(
            # 只有决定性证据才允许把同族旧版降成 superseded_ref；ambiguous 兜底
            # （含"同一本被写了两遍改号"）不做降级，免得把猜伪装成判。
            _demote_older(primary if decisive else None, seen.values()),
            key=lambda m: (m.code_key, m.role.value),
        )
    )
    if primary is None:
        return Codes(mentions=mentions, confidence=Confidence.AMBIGUOUS)
    return Codes(
        mentions=mentions,
        primary_key=primary.code_key,
        primary_display=primary.code_display,
        confidence=Confidence.PARSED if decisive else Confidence.AMBIGUOUS,
    )


def _role_for(sentence: str, pos: int, doc_name: str | None) -> Role:
    """按中文公告的真实句式判定角色。

    方向性很关键：「X 代替 Y」里 X 是新的、Y 是旧的；而「Y 同时废止」直接判旧。
    动词与编号必须落在同一个子句（逗号/冒号界定的片段）里才作数 ——
    「批准发布X，原Y同时废止」若按整句扫，"同时废止"会溅到 X 上（实测误伤）。

    判定只看子句内证据；「发布/实施」这类发布措辞放宽到整句，因为
    「编号为X，自2023年起实施」里 X 与"实施"天然分居两个子句。
    """
    bounds = [m.end() for m in _CLAUSE.finditer(sentence)]
    clause_start = max((b for b in bounds if b <= pos), default=0)
    ends = [m.start() for m in _CLAUSE.finditer(sentence)]
    clause_end = min((e for e in ends if e > pos), default=len(sentence))
    clause = sentence[clause_start:clause_end]
    head = clause[: pos - clause_start]
    tail = clause[pos - clause_start :]

    # “废止《X》GB 1-2020 第5.2.1条”的宾语是条款，不是整本标准。
    code = _CODE_RE.match(tail)
    if code and re.match(r"\s*第\s*\d+(?:\.\d+)*\s*条", tail[code.end():]):
        return Role.MENTIONED
    if any(w in head for w in _REVISION_WORDS):
        return Role.TARGET_OF_REVISION
    # 「废止GB 50016-2014」「废止《X》GB …」：动词在编号之前（编号是宾语）→ 旧版。
    # 「X 废止」是相反语序，由下面的 tail 规则处理；这里补真实公告里的另一种写法。
    if re.search(r"(?:废止|作废|取消)\s*(?:《[^》]*》)?\s*$", head):
        return Role.SUPERSEDED_REF
    # 「…代替/替代 X」：X 是被替代的宾语 → 旧版（「本标准代替Y」的 Y 也在这里判旧）
    # 允许宾语串（「代替Y1、Y2」的 Y2），但不允许纯数字年份（「代替Y（1999年版）」的 X 不算）
    if re.search(r"(?:代替|替代)(?:[^0-9A-Z]|\s*[A-Z]+/?[A-Z]*\s*\d{2,6}\s*[-—–－]\s*\d{4})*$", head):
        return Role.SUPERSEDED_REF
    # 「X 废止/作废/取消」：动词在编号之后、且后面没有别的编号接锅 → X 是旧版
    if re.search(r"(?:废止|作废|取消)(?:[^0-9A-Z]|\s*[A-Z]+/?[A-Z]*\s*\d{2,6}\s*[-—–－]\s*\d{4})*$", tail):
        return Role.SUPERSEDED_REF
    # 「X 代替」位于子句尾部（后面没有别的编号）→ X 是旧版；
    # 但「由X代替」里 X 是施动者（新版），是 primary 而非旧版
    if re.search(r"(?:代替|替代)[^A-Za-z0-9]*$", tail):
        if re.search(r"(?:由|被)[^A-Za-z0-9]*$", head):
            return Role.PRIMARY
        return Role.SUPERSEDED_REF
    # 「X 代替 Y」：X 后面同子句还有"代替"且另有一个编号 → X 是新的
    if any(w in tail for w in _REPLACE_WORDS):
        return Role.PRIMARY
    # 「编号为X，代替Y」：代替在下一个子句开头 → X 是新的
    nxt = sentence[clause_end:]
    nxt = nxt[: next((m.start() for m in _CLAUSE.finditer(nxt)), len(nxt))]
    if re.match(r"\s*(?:代替|替代)", nxt):
        return Role.PRIMARY
    # 「发布/批准/实施」这类泛动词只有落在编号所在子句、或整句只有一个编号时才作数：
    # 否则动词到底管哪个编号说不清（实测误伤：同页两个编号都被升成 primary）。
    # 句内没有发布动词就谈不上"动词提升"，直接走 doc_name 弱证据 / mentioned。
    publish_word = any(w in sentence for w in _PUBLISH_WORDS)
    if publish_word:
        n_codes = len({normalize_key(m.group(0)) for m in _CODE_RE.finditer(sentence)})
        if any(w in clause for w in _PUBLISH_WORDS) or n_codes == 1:
            return Role.PRIMARY
        # 动词存在但管不到本编号 → weak_primary（可当兜底，不作决定性证据）
        return Role.WEAK_PRIMARY
    # 仅凭 doc_name 命中同样只是弱证据：标题出现在正文不等于该编号是新版。
    if doc_name and _norm_name(doc_name) and _norm_name(doc_name) in _norm_name(sentence):
        return Role.WEAK_PRIMARY
    return Role.MENTIONED


def _code_stem(code_key: str) -> str:
    """GB/T50362-2022 → GB/T50362：同一标准的版本之间共享前缀+基号，年份不算。

    必须带前缀族：JGJ450-2018 与 JGJ/T450-2018 基号相同但不是同一个规范族，
    只比基号会把修订后的 JGJ/T450-2018 误降级成旧版（实测误伤）。
    """
    return code_key.rsplit("-", 1)[0]


def _year4(code_key: str) -> str | None:
    """取编号末尾 4 位年份；缺失或非 4 位数字返回 None（不把 '0' 当有效年份）。"""
    if "-" not in code_key:
        return None
    tail = code_key.rsplit("-", 1)[-1]
    return tail if len(tail) == 4 and tail.isdigit() else None


def _is_older_same_family(candidate: str, primary: str) -> bool:
    """同族且候选年份严格更早，才允许把它降级为 superseded_ref。

    2022 提到 2010 是引用旧版，2010 提到 2022 只是提及新版；同年/缺失年/
    非数字年份都没有"旧版被代替"的证据，一律不降（与 W2-3 的落库规则一致）。
    """
    if _code_stem(candidate) != _code_stem(primary):
        return False
    candidate_year = _year4(candidate)
    primary_year = _year4(primary)
    if candidate_year is None or primary_year is None:
        return False
    return int(candidate_year) < int(primary_year)


def _demote_older(primary: Mention | None, mentions) -> list[Mention]:
    """把「与 primary 同族同号且年份严格更早」的提及降级为 superseded_ref。

    实测场景：公告同页出现 GB/T50362-2022（新）与 GB/T50362-2005（旧）却都没命中
    代替/废止措辞时，同族同号的旧版就不该被当候选 —— 引用它等于引用废止版。
    降 MENTIONED / TARGET_OF_REVISION / PRIMARY：旧版即使被写成另一个“现批准”
    也要让位给同族最新 primary；weak_primary（弱证据）与 ambiguous 兜底不降。
    """
    if primary is None:
        return list(mentions)
    # primary 是 ambiguous 兜底（mentioned）时不做降级：没有决定性证据就把
    # 同族旧版降成 superseded_ref，等于把"猜"伪装成"判"。
    if primary.role not in (Role.TARGET_OF_REVISION, Role.PRIMARY):
        return list(mentions)
    out: list[Mention] = []
    for m in mentions:
        if (
            m.code_key != primary.code_key
            and m.role in (Role.MENTIONED, Role.TARGET_OF_REVISION, Role.PRIMARY)
            and _is_older_same_family(m.code_key, primary.code_key)
        ):
            m = Mention(m.code_key, m.code_display, Role.SUPERSEDED_REF, m.evidence)
        out.append(m)
    return out


def _norm_name(s: str) -> str:
    return re.sub(r"[《》〈〉\s（）()【】]", "", s or "")


def _choose_primary(mentions: tuple[Mention, ...]) -> tuple[Mention | None, bool]:
    """挑 primary，并回答「这是不是决定性证据」。

    target_of_revision 与 primary 同规则（P1-9 / ADR 0004 D4）：多个 target、
    或 target 与另一本规范的 primary 并存时，判不出「本次公告改的是哪一本」，
    返回 (None, False) 交 32；只有唯一 target（没有跨主体 primary 竞争）才算 parsed。
    """
    targets = [m for m in mentions if m.role is Role.TARGET_OF_REVISION]
    primaries = [m for m in mentions if m.role is Role.PRIMARY]
    if targets:
        if len(targets) > 1:
            if len({_code_subject(m.code_key) for m in targets}) > 1:
                # 句式 A：两本标准各改各的号 —— 不许按 code_key 大小挑一个
                return None, False
            # 同一本被写了两遍改号（异常排版）：给年份最新的一条兜底，
            # 但「多个 target」本身不是决定性证据，confidence 只能是 ambiguous。
            return max(targets, key=lambda m: _year(m.code_key)), False
        target = targets[0]
        if any(_code_subject(p.code_key) != _code_subject(target.code_key) for p in primaries):
            # 句式 B：公告发布的是另一本，target 只是顺带提及的修订 —— 判不出主体
            return None, False
        if primaries:
            # target 与 primary 指向同一本时，年份更新的一版才是本次发布的版本：
            # 「现批准 GB/T50362-2022；局部修订改号为 GB/T50362-2021」不能把 2021 当新稿。
            return max((target, *primaries), key=lambda m: _year(m.code_key)), True
        return target, True
    if len(primaries) == 1:
        return primaries[0], True
    if not primaries:
        # 没有决定性证据时的兜底：alive 里若混着 weak_primary 也一并候选，
        # 但兜底 primary 的 confidence 仍是 ambiguous（classify 的 decisive 判定把关）。
        alive = [m for m in mentions if m.role is not Role.SUPERSEDED_REF]
        if len(alive) == 1:
            return alive[0], False
        if not alive:
            # 全是旧版时没有资格猜 primary：返回 None，交 ambiguous 给人
            return None, False
        return max(alive, key=lambda m: _year(m.code_key)), False
    if len({_code_stem(m.code_key) for m in primaries}) > 1:
        # 多个 primary 却分属不同规范族：泛动词同时喂饱了不止一个编号，
        # 谁才是本次发布判不出来 —— 返回 None，交 ambiguous 给人（不许按年份蒙）。
        return None, False
    return max(primaries, key=lambda m: _year(m.code_key)), True


def _code_subject(code_key: str) -> str:
    """同一本规范的主体号：去掉末尾年份与 /T 推荐标记。

    分族检查要能同时区分两件事：
      · JGJ450-2018 与 JGJ/T450-2018 是同一本规范的两个编号写法（局部修订改写编号）；
      · GB55037 与 GB/T50378 是两本书。
    DG/TJ08-2007-2026 这类「年版」编号的末尾年份是版次，主体是 DG/TJ08-2007。
    """
    base = re.sub(r"-\d{4}$", "", code_key or "")
    return base.replace("/T", "")


def _year(code_key: str) -> str:
    parts = code_key.rsplit("-", 1)
    return parts[-1] if len(parts) == 2 else "0"
