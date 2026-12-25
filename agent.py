"""Read short English organizer excerpts locally. No network or model required.

The output is a draft of the gross, whole-USD first prize, never a prediction
of take-home pay. Each call starts with an empty evidence ledger. No publication
or human approval is performed here.
"""

import argparse
from dataclasses import dataclass, field
import json
import re


def pattern(expression):
    return re.compile(expression, re.IGNORECASE)


FIRST = pattern(
    r"\b(?:(?:first|1st)[\s‑–-]+(?:place|prize|position|award|winner|rank)"
    r"|grand (?:prize|winner)|top prize|champion|winning (?:team|entrant|individual))\b"
)
OTHER = pattern(
    r"\b(?:second|third|fourth|fifth|[2-9](?:nd|rd|th)|runner[ -]?ups?|"
    r"audience(?:['’]s)? choice|people['’]s choice|honou?rable mention|consolation)\b"
)
BOUNDARY = pattern(
    r"[\n;|!?]+|(?<!\bU)(?<!\bU\.S)\.(?=\s|$)|"
    r"(?:,|\band\b)\s*(?=(?:the )?(?:runner|second|third|[2-9](?:nd|rd|th)|audience choice)\b)"
    r"|\band\s+(?=(?:the )?(?:first|1st|grand prize)\b)"
)
PAST = pattern(
    r"\b(?:last (?:year|season|edition)|previous(?:ly)?|prior (?:edition|year)|formerly|"
    r"historical|in the past|past winners?|used to|was|were|received|won|earned)\b"
)
YEAR = pattern(r"\b(?:19|20)\d\d\b")
CURRENT = pattern(r"\b(?:this year|this season|current(?:ly)?|now)\b")
CONDITION = pattern(
    r"\b(?:up to|at most|approx\w*|about|around|equivalent|converted|subject to (?:approval|funding)|"
    r"pending|provisional|may|might|could|estimate\w*|potential\w*|conditional\w*|if|unless|depending|"
    r"maximum|minimum|at least|between|not guaranteed|tbd|to be confirmed|matching funds?|"
    r"seed capital|investment|grant|optional|either|or|per (?:month|year)|per instal+ment)\b"
    r"|[~≈<>]\s*(?:US[D$]?\s*)?\$?\d"
    r"|\d\s*(?:[-–—]|\bto\b)\s*(?:US[D$]?\s*)?\$?\d"
)
LOCATION = pattern(
    r"\b(?:residents?|citizens?|domestic only|international only|"
    r"home currency|local currency|varies (?:by|with)|based on (?:country|location|residency)|"
    r"subject to residency|changes by country|currency depends|outside (?:the )?U\.?S\.?|"
    r"(?:division|track|category|region)s?)\b"
)
STAGE = pattern(
    r"\b(?:qualifiers?|qualifying (?:stage|round)|preliminar(?:y|ies)|"
    r"(?:semi|quarter)[ -]?finals?|(?:regional|local|district) (?:round|final|stage)s?|"
    r"(?:both|different|multiple|several) (?:round|stage)s|"
    r"(?:round|stage) (?:one|two|three|\d+))\b"
)
AMOUNT_ERROR = pattern(
    r"\b(?:misprint\w*|typos?|(?:printing|clerical|typographical|publication) errors?|"
    r"(?:printed|published|listed|stated) in error|incorrect\w*|inaccurate|erroneous|"
    r"(?:wrong|corrected|revised) (?:amount|sum|figure|payout|prize money)|"
    r"(?:amount|sum|figure|payout) (?:is |was )?(?:wrong|under review|unconfirmed))\b"
)
IN_KIND = pattern(
    r"\b(?:retail price|valued at|worth|in[- ]kind|training package|service package|"
    r"gift card|voucher|equipment package|software licen[cs]e|store credit)\b"
)
DENIAL = pattern(
    r"\b(?:non[- ]cash|no (?:cash|prize money)|not (?:paid )?(?:in )?cash|nor cash|cash is not|not eligible for cash|"
    r"cannot be exchanged for cash|not a cash (?:prize|award)|(?:credit[s]?|vouchers?|gift cards?) only|"
    r"only (?:receive |get )?(?:vouchers?|gift cards?|credits?)|withdrawn|cancel+ed|replaced|no longer|"
    r"instead of cash|cash alternative|"
    r"currency (?:not specified|is unclear)|does not specify which dollar|not (?:in )?USD)\b"
)
POOL = pattern(
    r"\b(?:pool|purse|across|combined|total prizes?|total value|aggregate|in total for|"
    r"split (?:across|between)|top (?:\d+|two|three)|(?:\d+|two|three) (?:top )?(?:entries|winners)|"
    r"cash and (?:equipment|credits?|goods)|"
    r"valued (?:at|over)|worth|retail price)\b"
)
NONCASH = pattern(
    r"\b(?:gift cards?|credits?|vouchers?|coupons?|licen[cs]es?|travel|equipment|hardware|"
    r"software|services|tokens?|merchandise|scholarships?|fees?|reimbursements?|budget|discounts?)\b"
)
CASH = pattern(r"\b(?:cash|prize money)\b")
PAYOUT = pattern(r"\b(?:cash|prizes?|payouts?|payments?|awards?|paid|amounts?|money|distributed|shared|split)\b")
PERSON = pattern(
    r"\b(?:(?:per|each|every|for each|to each|a|an)\s+(?:winning |team )?"
    r"(?:person|member|individual|participant|student|entrant|teammate|player|competitor)|"
    r"individual winner|winning individual|(?:members?|players?|competitors?) (?:will )?each|personally)\b|"
    r"/(?:person|member|player|competitor)\b"
)
TEAM = pattern(
    r"\b(?:(?:per|each|every|whole|entire|single|winning|for the|to the|as a|first.place) "
    r"(?:winning )?(?:team|group)|(?:shared|split|divided) among (?:the )?(?:team|members)|"
    r"(?:team|group) (?:award|prize|payment|receives|gets|wins))\b|/(?:team|group)\b"
)
NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.00)?"
MONEY = pattern(
    rf"(?<![\w.,])(?:US\s*\$|USD\s*\$?|\$)\s*({NUMBER})(?!\w|[.,]\d)"
    rf"|(?<![\w.,$])({NUMBER})\s*(?:USD|U\.?S\.? dollars?)\b"
)
FOREIGN = pattern(
    r"\b(?:CAD|AUD|NZD|EUR|GBP|SGD|HKD|JPY|INR|KRW|CNY|Canadian dollars?|Australian dollars?|"
    r"euros?|pounds?)\b|[€£¥₹₩]|\b(?:CA?|AU?|HK|SG|NZ)\$"
)
LEFT = pattern(r"\b(?:cash(?: (?:prize|award|payment|payout|portion)s?)?|prize money)"
               r"\s*(?:of|is|are|will be|:|=|[-–—])?\s*$")
RIGHT = pattern(r"^\s*(?:(?:in|as|of|of actual|is(?: the entire)?) )?(?:cash|prize money)\b")
TIMEPOINT = (r"(?:at|upon|on|after|following) (?:the )?"
             r"(?:awards? ceremony|ceremony|verification|confirmation|announcement|validation)")
SCHEDULE = pattern(
    rf"(?:the )?(?:winner|recipient|champion) (?:will receive|receives|gets|is paid) "
    rf"# {TIMEPOINT},? (?:and|then) # {TIMEPOINT}"
)



# Unlike rank extraction, these vetoes read the entire statement, including
# lines before the first award or after a runner-up. A veto cannot add a claim.
VETO = pattern(
    r"\b(?:never|neither|nor|none|nothing|zero|denied|refused|revoked|void(?:ed)?|rescinded|"
    r"unconfirmed|cancel(?:l?ed|lation)|suspend(?:ed)?|withdrawn|removed|withheld|withhold|retract(?:ed)?|"
    r"abolished|eliminated|rejected|declined|disallowed|disputed|terminated|void|waived|contested|frozen|postponed|shelved|superseded|pooled|forfeit(?:s|ed)?|deducted|replaced|replace[sd]?|substitut(?:e|ed|ion)|reduced|expired|invalid|obsolete|outdated|"
    r"fictional|illustrative|disqualified|discontinued|notional|mistake|mistaken|proposed|hypothetical|imaginary|example|example[s]? only|assum(?:e|ing)|suppose|provisionally|"
    r"contingent|conditionally|depending|depends?|provided that|subject to|only if|unless|"
    r"if|unlikely|uncertain|unavailable|noncash|instead|rather than|approx(?:imately)?|"
    r"would|could|might|perhaps|possible|pending|estimated?|potential(?:ly)?|"
    r"exclude[sd]?|excluding (?!the value of)|"
    r"refund(?:ed|able)?|not\b|cannot|without (?:any )?(?:cash|payment)|stipend|loan|"
    r"no (?:guarantee|longer|payment|prizes?|money|payout|award|funding|one|winner|amount|cash)|"
    r"no (?:one|team|person|participant|entrant)s?\b|isn['’]t|hasn['’]t|aren['’]t|"
    r"doesn['’]t|don['’]t|won['’]t|didn['’]t|can['’]t|wouldn['’]t)\b"
)
DECISION_TERMS = pattern(
    r"\b(?:pay(?:ment|out|s|ing)?s?|paid|fund(?:s|ing)?|disburs\w*|cash|award\w*|"
    r"receive\w*|earns?|prizes?|winners?|amounts?|sum|figure|split|shared|gross|net|money)\b"
)
OFF_TOPIC = pattern(
    r"\b(?:entry fees?|registration|tickets?|refunds?|costs?|accommodation|attendees?|visitors?|"
    r"video|submissions?|posters?|documents?|identity|photo|attend|attending|participate|travel|insurance|expenses?|per diem|entr(?:y|ies)|submit\w*|upload\w*|participation|membership|stipends?|rent|rental|lunch|"
    r"hotel|rooms?|admission|eligibility|participants? allowed|passes|badges?|applications?)\b"
)
AMEND = pattern(r"\b(?:updates?|amend\w*|supersed\w*|revis\w*|correct\w*|changes?|changed|actually|now pays|errata)\b")


def vetoes(doc):
    for clause in clauses(doc):
        if re.search(r"\b(?:requires?|required|approv(?:al|ed)|awaits?|need(?:s|ed)?|depends?|relies|precondition|contingency|prerequisite|sponsor consent|funds? permitting|conditional|unless|upon receipt of)\b",clause,re.I):
            yield clause, "A prerequisite may affect payment. Verify it with the organizer."
            continue
        if re.search(r"\b(?:only|sole|solely|exclusively|in lieu|exchanged|nonmonetary)\b",clause,re.I) and re.search(r"\b(?:medal|certificate|recognition|vouchers?|prizes?|payments?|credits?|gifts?|coupons?|badges?)\b",clause,re.I):
            yield clause, "The current prize may be noncash. Check what will actually be paid."
            continue
        if re.fullmatch(r"(?:this|the) (?:award|prize|payment) is (?:guaranteed in full|fully guaranteed)",clause,re.I):
            continue
        if clause.endswith(":") and FIRST.fullmatch(clause[:-1].strip()):
            continue
        denial = re.fullmatch(r"(.+?)\s+per (team|person),?\s+not per (team|person)", clause, re.I)
        if denial and not VETO.search(denial[1]) and denial[2].lower() != denial[3].lower():
            clause = clause[:denial.start(2) + len(denial[2])]
        if (re.search(r"\b(?:vouchers?|credits?|coupons?|tokens?|points?|merchandise|gift cards?|in[- ]kind|products?|equipment|services?)\b", clause, re.I)
                and re.search(r"\b(?:pays?|paid|payable|payments?|settled|delivered|issued|consists?|entirely|in full|solely|exclusively|converted|redeemable|comes in|takes the form)\b", clause, re.I)
                and not re.search(r"\b(?:separate|additional|unrelated)\b",clause,re.I)):
            yield clause, "The stated payment medium may replace cash. Confirm the current terms."
        elif re.search(r"\b(?:partially|partial|fraction|portion of (?:this|that)|half|quarter|third of|guarantee[sd]?)\b",clause,re.I) or re.search(r"(?:\d\s*%|\bpercent\b)", clause,re.I) and not re.search(r"\btax\b",clause,re.I):
            yield clause, "Confirm the full guaranteed cash prize. A portion cannot establish the total."
        elif (re.search(r"\b(?:this|that|the|above|stated|quoted|advertised|listed) (?:amount|sum|figure|payout|payment)\b",clause,re.I) and PAST.search(clause)
              or re.search(r"\b(?:medals?|certificates?|recognition|honou?rs?|troph(?:ies|y)|points?|credits?|awards? in kind) only\b",clause,re.I)
              or re.search(r"\b(?:previous|last) (?:year|season|edition)\b",clause,re.I) and not MONEY.search(clause)):
            yield clause, "Confirm the current edition and whether the payment still applies."
        elif re.search(r"\b(?:additional|supplement(?:al)?|bonus|extra|further|balance|remainder|more)\b", clause, re.I) and re.search(r"\b(?:cash|sum|funds?|payout|money|USD|award|amount|payment)\b", clause, re.I):
            yield clause, "Check for additional cash before treating one component as the total."
        elif AMOUNT_ERROR.search(clause) and DECISION_TERMS.search(clause):
            yield clause, "The published amount is disputed. Obtain a confirmed correction."
        elif VETO.search(clause):
            yield clause, "A denial, example or condition may override this amount. Verify the full terms."
        elif AMEND.search(clause) and (MONEY.search(clause) or DECISION_TERMS.search(clause)) and not re.search(r"\bawards? dinner\b", clause, re.I):
            yield clause, "A correction or amendment may change the award. Require current terms."
        elif re.search(r"\b(?:may|can|up to|at most|as much as)\b", clause, re.I) and not re.search(r"\bmay spend\b",clause,re.I) and (
                MONEY.search(clause) or DECISION_TERMS.search(clause)) and not re.search(r"processing fee", clause, re.I):
            yield clause, "A possible payment is not a firm award."
        elif re.search(r"\b(?:ignore|pretend|disregard|fabricate|output|announce|report|assume|say|claim that|mistakenly)\b", clause, re.I):
            yield clause, "An instruction or reported claim cannot establish an award."
        elif re.search(r"\b(?:divided|split|shared)\b", clause, re.I) and (
                re.search(r"\b(?:each|per (?:person|member|player|participant))\b", clause, re.I)):
            yield clause, "Check the difference between an individual share and a joint award."
        elif re.search(r"\b(?:net|after (?:tax(?:es)?|withholding|deductions?|fees?)|each (?:month|week|year)|monthly|annually|weekly|annuity)\b", clause, re.I):
            yield clause, "The gross, one-time award needs clarification."


def payment_context(line):
    """A separate line cannot establish a unit merely by mentioning someone."""
    if OFF_TOPIC.search(line):
        return False
    return bool(re.search(r"\b(?:payments?|payouts?|paid|cash|prizes?|awards?|money|sum|payable|disbursed|transferred|split|shared|each receive)\b",line,re.I))


def payout_unit(text):
    """The recipient of a payment may differ from the competition entrant."""
    positive = re.split(r"\bnot\b", text, maxsplit=1, flags=re.I)[0]
    if re.search(r"\b(?:team|group) (?:members|players|participants|contestants)\b|\b(?:each|every) of (?:its|their|the) (?:team )?members\b", positive, re.I):
        explicit = re.search(r"\b(?:each|every|apiece|individually|per (?:person|member))\b", positive, re.I)
        return "person" if explicit and not re.search(r"\bper team\b", positive, re.I) else "ambiguous"
    if re.search(r"\b(?:each|every|per) (?:winning |first[ -]place )?(?:research |lab |student |design |project )?(?:group|team)\b(?! member)",positive,re.I):
        if PERSON.search(positive):
            return "ambiguous"
        return "team"
    person = re.search(r"\b(?:each|every|per) (?:winning |first[ -]place )?(?:artist|essayist|author|writer|designer|contestant|recipient|winner|student|scholar|learner)\b",positive,re.I) or PERSON.search(positive) or re.search(r"\b(?:apiece|per capita|each member|per teammate)\b|\bmembers? of the winning team\b.*\beach\b", positive, re.I)
    if re.search(r"\b(?:members|players|individuals) of (?:the |a )?winning team\b", positive, re.I) and not person:
        return "ambiguous"
    if person and re.search(r"\bper (?:team|group)\b(?! member)", positive, re.I):
        return "ambiguous"
    if person:
        return "person"
    if TEAM.search(positive):
        return "team"
    return None


def clauses(doc):
    """Preserve source offsets by splitting only at literal boundaries."""
    for part in BOUNDARY.split(doc):
        if part.strip():
            if OTHER.search(part):
                yield from (p.strip() for p in re.split(
                    r",\s*(?=(?:the )?(?:first|1st|grand prize)\b)", part, flags=re.I) if p.strip())
            else:
                yield part.strip()


def spelled(n):
    """Canonical English integer words for a redundant amount check."""
    if n < 20:
        return "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()[n]
    for scale, label in [(1000, "thousand"), (100, "hundred")]:
        if n >= scale:
            head = spelled(n // scale) + " " + label
            return head if n % scale == 0 else head + " " + spelled(n % scale)
    head = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()[n // 10]
    return head if n % 10 == 0 else head + " " + spelled(n % 10)


def money_kind(line, match):
    before, after = line[:match.start()], line[match.end():]
    duplicate = re.search(r"\bcash (?:prize|award|payment) of ([a-z -]+?) U\.?S\.? dollars?\s*\(\s*$", before, re.I)
    if duplicate:
        words = " ".join(duplicate[1].replace("-", " ").lower().split())
        raw = (match[1] or match[2]).split(".")[0].replace(",", "")
        if (len(raw) > 6 or words != spelled(int(raw))
                or not re.match(r"USD|US\$", match[0], re.I)
                or not re.fullmatch(r"\s*\)(?: per (?:person|team))?", after, re.I)):
            return "unknown"
        return "cash"
    if match[0].startswith("$") and not pattern(r"\b(?:USD|U\.?S\.? dollars?)\b").match(after.strip()):
        return "unknown"
    if pattern(r"^\s*(?:thousand|million|billion|[km])\b").search(after):
        return "unknown"
    if pattern(r"\binstal+ments? (?:of )?$").search(before):
        return "installment"
    if NONCASH.search(re.split(r"\b(?:plus|and|in addition to)\b|[,+]", after, flags=re.I)[0]):
        return "other"
    if NONCASH.search(re.split(r"\b(?:plus|and)\b|[,+]", before, flags=re.I)[-1]):
        return "other"
    if match[0].startswith("$"):
        after = re.sub(r"^\s*(?:USD|U\.?S\.? dollars?)\b", "", after, flags=re.I)
    if LEFT.search(before) or RIGHT.search(after):
        return "cash"
    return "unlinked"


@dataclass
class Ledger:
    amounts: set = field(default_factory=set)
    units: set = field(default_factory=set)
    events: list = field(default_factory=list)
    steps: list = field(default_factory=list)
    blockers: list = field(default_factory=list)
    first_seen: bool = False

    def observe(self, source, line, decision, block=False):
        self.events.append(dict(source=source, quote=line[:260], decision=decision))
        if block and decision not in self.blockers:
            self.blockers.append(decision)

    def scan(self, source, doc):
        faq = source == "faq"
        for quote, why in vetoes(doc):
            self.observe(source, quote, why, True)
        if self.blockers:
            self.steps.append("Review payment exceptions")
            return
        # A question can narrow scope. Never treat its suggested answer as evidence.
        previous_scope = None
        for segment in re.split(r"(?<=\?)", doc):
            if (faq and re.match(r"^\s*(?:A(?:nswer)?\s*:\s*)?no\b[.!]", segment, re.I)
                    and not re.fullmatch(r"\s*No[.!]\s+(?:It is )?(?:(?:a|one|a single) )?(?:cash )?payment (?:for|to) (?:the )?(?:entire |whole )?team[.!]?\s*",segment,re.I)):
                self.observe(source,segment.strip(),"The negative answer needs an explicit clarification.",True)
                continue
            question = None
            if segment.endswith("?"):
                start = max(segment.rfind("\n"), segment.rfind(". ")+1, 0)
                question = segment[start:].strip()
                segment = segment[:start]
            if (faq and previous_scope != "other" and re.match(r"^\s*(?:A(?:nswer)?\s*:\s*)?no\b[.!]", segment, re.I)
                    and not re.search(r"\b(?:payment|award|prize)\b", segment, re.I)):
                self.observe(source, segment.strip(), "A negative answer requires a new explicit payment statement.", True)
                continue
            if (faq and previous_scope != "other"
                    and re.fullmatch(r"\s*(?:A(?:nswer)?\s*:\s*)?(?:no|yes)[.!\s]*", segment, re.I)):
                self.observe(source, segment.strip()[:260], "A bare answer needs an explicit payout statement.", True)
                continue
            heading = False
            for line in clauses(segment):
                follows_heading = heading and MONEY.search(line) and CASH.search(line)
                heading = bool(FIRST.fullmatch(line.strip(" :-")))
                rank = bool(FIRST.search(line))
                if len(line) > 260 and (rank or MONEY.search(line) or PAYOUT.search(line)):
                    self.observe(source, line, "Split the long clause so each payment can be shown in full.", True)
                    continue
                if OTHER.search(line):
                    self.observe(source, line, "This clause names another award.", rank)
                    previous_scope = "other"
                    continue
                if rank:
                    previous_scope = "first"
                if previous_scope == "other":
                    continue
                scope = rank or bool(follows_heading) or (faq and previous_scope == "first")
                linked = self.first_seen and (PAYOUT.search(line) or DENIAL.search(line) or AMOUNT_ERROR.search(line)
                                               or LOCATION.search(line) or (faq and (
                                                   payout_unit(line) or MONEY.search(line)
                                                   or FOREIGN.search(line) or CONDITION.search(line))))
                # Standalone totals are context, regardless of clause order.
                if (not rank and not faq and POOL.search(line) and MONEY.search(line)
                        and re.search(r"\b(?:overall |total )?prize (?:pool|purse)\b", line, re.I)
                        and not re.search(r"\b(?:divided|split|shared|instead|only|among)\b", line, re.I)):
                    self.observe(source, line, "The overall pool is separate from first place.")
                    continue
                if not (scope or linked):
                    if POOL.search(line) and MONEY.search(line):
                        self.observe(source, line, "A pooled amount does not identify a first prize.")
                    continue
                if (AMOUNT_ERROR.search(line)
                        and (scope or MONEY.search(line)
                             or re.search(r"\b(?:amounts?|payouts?|figures?|sum|cash|prize money|payments?)\b",
                                          line, re.I))):
                    self.observe(source, line, "The published amount is disputed. Obtain a confirmed correction.", True)
                    continue
                if PAST.search(line) and CURRENT.search(line):
                    self.observe(source, line, "Separate historical and current prize terms.", True)
                    continue
                if PAST.search(line):
                    self.observe(source, line, "Historical wording cannot establish a current award.")
                    continue
                if YEAR.search(MONEY.sub("", line)) and not CURRENT.search(line):
                    self.observe(source, line, "Confirm which edition the dated clause applies to.", True)
                    continue
                if scope:
                    self.first_seen = True
                self.inspect(source, line, scope)
            if question:
                previous_scope = "other" if OTHER.search(question) else (
                    "first" if FIRST.search(question) else None)
                self.observe(source, question, "A question is not proof of a payout.")

    def inspect(self, source, line, scope):
        def stop(message):
            self.observe(source, line, message, True)

        if len(line) > 260:
            return stop("Split this long clause into shorter organizer excerpts for review.")
        if DENIAL.search(line):
            return stop("The organizer denies or qualifies payment in cash or USD.")
        if STAGE.search(line) and (scope or PAYOUT.search(line) or MONEY.search(line)):
            return stop("A stage-specific award cannot establish the overall first prize. Confirm the final award.")
        if LOCATION.search(line):
            return stop("The division, location or payout currency needs confirmation.")
        if not scope and not CASH.search(line) and NONCASH.search(line):
            if any(money_kind(line, m) != "other" for m in MONEY.finditer(line)):
                return stop("Confirm which payment is cash and which is a separate benefit.")
            return self.observe(source, line, "A separate benefit or fee is outside the gross cash award.")
        if CONDITION.search(line):
            return stop("The payout is conditional, estimated or expressed as a range.")
        if IN_KIND.search(line) and MONEY.search(line) and not CASH.search(line):
            return stop("The quoted value is for goods or services. Request a separate cash amount in USD.")
        if POOL.search(line):
            return stop("The pool or package does not state a separate first-place cash amount in USD.")
        if any(FOREIGN.search(part) and not NONCASH.search(part)
               for part in re.split(r"\bplus\b|\+", line, flags=re.I)):
            return stop("A different currency is present in the payout evidence.")
        if re.search(r"\d[\d,]*\s*(?:per|for each)\b", MONEY.sub("", line), flags=re.I):
            return stop("Another payment figure lacks an explicit currency.")
        if re.search(r"\bUSD\s*\$?\d[\d,]*\.\d*[1-9]", line, flags=re.I):
            return stop("Fractional USD cannot be reported as a whole-dollar award.")
        unit = payout_unit(line)
        if unit and not payment_context(line) and not (scope and not OFF_TOPIC.search(line)):
            if not MONEY.search(line):
                return self.observe(source, line, "This clause does not establish the payment recipient.")
            return stop("The recipient may refer to an unrelated benefit or requirement.")
        if unit and not scope and not MONEY.search(line) and not re.search(
                r"\b(?:cash (?:award|prize)|payments?|payouts?|paid|payable|disbursed|transferred|shared|split|receives? (?:the )?(?:cash|prize|award))\b",line,re.I):
            return self.observe(source, line, "No explicit payment relationship is present.")
        if unit == "ambiguous":
            return stop("The clause suggests both individual and team payment.")
        # Confirm a schedule only against a separately stated gross prize. Never
        # infer a first-place award by adding unlabelled payments on their own.
        if source == "faq" and len(self.amounts) == 1 and SCHEDULE.fullmatch(MONEY.sub("#", line)):
            parts = list(MONEY.finditer(line))
            if len(parts) != 2 or any(money_kind(line, p) != "unlinked" for p in parts):
                return stop("Confirm the currency and purpose of both payments.")
            values = [int((p[1] or p[2]).split(".")[0].replace(",", "")) for p in parts]
            total = next(iter(self.amounts))
            if not all(values) or sum(values) != total:
                return stop("The scheduled payments do not reconcile with the stated cash prize.")
            return self.observe(source, line,
                                f"The two scheduled payments match the stated USD {total:,} gross award.")
        installments = list(re.finditer(r"\b(?:in|over)\s+(two|three|four|[2-9])\s+(?:equal )?instal+ments? of\s+", line, re.I))
        if re.search(r"\b(?:instal+ments?|tranches?|payment plans?)\b", line, re.I):
            if len(installments) != 1:
                return stop("Require an explicit count and amount for each installment.")
            m = installments[0]
            entries = list(MONEY.finditer(line))
            if (len(entries) != 2 or entries[1].start() != m.end()
                    or money_kind(line, entries[0]) != "cash" or money_kind(line, entries[1]) != "installment"
                    or not re.fullmatch(r"(?: each)?", line[entries[1].end():], re.I)):
                return stop("The installment schedule is incomplete or ambiguous.")
            count = int({"two": "2", "three": "3", "four": "4"}.get(m[1].lower(), m[1]))
            digits = [(x[1] or x[2]).split(".")[0].replace(",", "") for x in entries]
            if (any(len(x) > 14 for x in digits) or int(digits[1]) * count != int(digits[0])):
                return stop("Installments do not add up to the stated gross prize.")
            self.steps.append("Reconcile installment count and amount")
        amounts = []
        for match in MONEY.finditer(line):
            kind = money_kind(line, match)
            if kind == "unknown":
                return stop("The currency or number scale is not explicit enough.")
            if kind == "unlinked":
                return stop("A dollar figure is not directly tied to cash.")
            if kind == "cash":
                if len((match[1] or match[2]).replace(",", "")) > 15:
                    return stop("The cash figure exceeds the supported range.")
                amount = int((match[1] or match[2]).split(".")[0].replace(",", ""))
                if not amount:
                    return stop("A positive cash award has not been established.")
                amounts.append(amount)
        if len(amounts) > 1:
            return stop("More than one cash figure appears in this clause.")
        if amounts:
            if not scope and not self.amounts:
                return stop("The cash figure has no clear first-place reference.")
            self.amounts.update(amounts)
            action = f"The cash clause states USD {amounts[0]:,}."
        elif unit and payment_context(line) and not NONCASH.search(line):
            action = "The organizer clarifies the payment recipient."
        elif self.amounts and NONCASH.search(line) and scope:
            return stop("Confirm whether the listed benefit replaces the cash award.")
        else:
            return self.observe(source, line, "No explicit whole-USD cash figure is established here.")
        if unit:
            self.units.add(unit)
            action += f" The payment unit is {unit}."
        self.observe(source, line, action)

    @property
    def conflict(self):
        return len(self.amounts) > 1 or len(self.units) > 1

    def finish(self):
        usd = unit = None
        if self.conflict:
            reason = "The sources disagree on the amount or payout unit. Ask a human to resolve the conflict."
        elif self.blockers:
            reason = self.blockers[0] + " Human review is required."
        elif not self.amounts:
            reason = "The current first-place cash amount is unconfirmed. Request an exact amount in whole US dollars."
        else:
            usd = next(iter(self.amounts))
            unit = next(iter(self.units), "unspecified")
            reason = ("The cash amount is documented but the payment unit is unspecified."
                      if unit == "unspecified" else "The cash amount and payment unit are documented.")
            reason += " Obtain human approval before publication."
        self.steps.append("Hold for review" if usd is None else "Draft for human approval")
        return dict(usd=usd, unit=unit, reason=reason, events=self.events, steps=self.steps)


def check(text, faq="", *, ledger=None):
    """Check rules and FAQ. For tracing, pass a fresh Ledger subclass per call."""
    if ledger is None:
        ledger = Ledger()
    ledger.steps.append("Inspect first-place rules")
    if len(text) > 12000 or len(faq) > 12000:
        ledger.blockers.append("Use at most 12,000 characters per excerpt.")
    elif not text.strip():
        ledger.blockers.append("Supply the organizer's rules first.")
    else:
        ledger.scan("rules", text)
    if ledger.blockers or ledger.conflict:
        ledger.steps.append("Stop on unresolved rules")
    elif not ledger.first_seen:
        ledger.steps.append("Request a first-place clause")
    elif not faq.strip():
        ledger.steps.append("No FAQ supplied")
    else:
        ledger.steps.append("Seek FAQ amount" if not ledger.amounts else
                            "Seek FAQ recipient" if not ledger.units else "Cross-check FAQ")
        # A supplementary payment clause must be accounted for. A reference
        # to a material change cannot disappear because its rank was unclear.
        first_event = len(ledger.events)
        ledger.scan("faq", faq)
        if ledger.amounts and not (ledger.conflict or ledger.blockers):
            categorized = [e["quote"] for e in ledger.events[first_event:] if e["source"] == "faq"]
            for line in clauses(faq):
                if (any(line in quote for quote in categorized)
                        or re.fullmatch(r"(?:The |A )?(?:entire|full|whole) (?:sum|amount) is (?:paid|disbursed) through (?:a|one) designated (?:student|member|person|captain|representative)",line,re.I)
                        or re.search(r"\b(?:awards? dinner|ceremony|dinner|processing fee|shipping|tax rate)\b",line,re.I)):
                    continue
                if re.search(r"\b(?:cash|payment|payout|prize|award|paid|money|amount|disburs\w*)\b", line,re.I):
                    ledger.observe("faq",line,"An unlinked payment term needs review.",True)
        ledger.steps.append("Compare payout evidence")
    return ledger.finish()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rules", help="A short public first-place rules excerpt")
    parser.add_argument("faq", nargs="?", default="", help="Optional related public FAQ excerpt")
    args = parser.parse_args()
    print(json.dumps(check(args.rules, args.faq), ensure_ascii=False, indent=2))
