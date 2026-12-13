"""Extract phrase groups from the app's phrases.ts into JSON (source of truth stays in the app)."""
import json, re, sys
src = open(sys.argv[1], encoding="utf-8").read()
consts = {}
for m in re.finditer(r"const (\w+) = \[(.*?)\] as const;", src, re.S):
    consts[m.group(1)] = re.findall(r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"", m.group(2))
def strings(body):
    out = []
    for tok in re.finditer(r"\.\.\.(\w+)|'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"", body):
        if tok.group(1):
            out += [a or b for a, b in consts[tok.group(1)]]
        else:
            out.append((tok.group(2) or tok.group(3)).replace("\\'", "'"))
    return out
def block(name):
    m = re.search(r"const %s(?:: [^=]+)? = \{(.*?)\n\};" % name, src, re.S)
    return {k: strings(v) for k, v in re.findall(r"\n  (\w+): \[(.*?)\n  \],", m.group(1), re.S)}
data = {"weather": block("PHRASES"), "errors": block("ERROR_PHRASES")}
json.dump(data, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
print({k: len(v) for k, v in data["weather"].items()}, sum(len(v) for v in data["weather"].values()))
