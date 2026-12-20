"""Public-data analysis (M2) for PA1: language mixing, informality and label imbalance in KazSAnDRA.
Usage: python -I kazsandra_analysis.py <dir with 06_sc_train_ib.csv, 09_sc_valid.csv, 10_sc_test.csv> <out.json>
Heuristics are deliberately simple and documented; they give estimates, not gold labels."""
import sys, re, json, random
import pandas as pd

d, out = sys.argv[1], sys.argv[2]
df = pd.concat([pd.read_csv(f"{d}/{f}.csv") for f in ("06_sc_train_ib", "09_sc_valid", "10_sc_test")], ignore_index=True)
df["text"] = df["text"].astype(str)
KZ = re.compile(r"[әғқңөұүһіӘҒҚҢӨҰҮҺІ]")
LAT = re.compile(r"[A-Za-z]")
CYR = re.compile(r"[А-Яа-яЁё]")
RU_MARKERS = {"очень","это","что","как","все","всё","для","только","просто","мне","есть","нет","спасибо",
              "хорошо","отлично","когда","почему","можно","нужно","уже","еще","ещё","было","был","но","прошу","пожалуйста"}
WORD = re.compile(r"[A-Za-zА-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІі]+")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
ELONG = re.compile(r"([A-Za-zА-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІі])\1{2,}")
PUNCT = re.compile(r"[!?.]{3,}")

def feats(t):
    w = [x.lower() for x in WORD.findall(t)]
    ru = sum(1 for x in w if x in RU_MARKERS)
    kz = bool(KZ.search(t))
    return dict(n_words=len(w), has_kz=kz, has_lat=bool(LAT.search(t)), has_cyr=bool(CYR.search(t)),
                ru_markers=ru, emoji=bool(EMOJI.search(t)), elong=bool(ELONG.search(t)), punct=bool(PUNCT.search(t)))
F = pd.DataFrame([feats(t) for t in df["text"]])
df = pd.concat([df, F], axis=1)
df["mixed_est"] = df.has_kz & (df.ru_markers >= 1)
df["no_kz_letters"] = ~df.has_kz
df["ru_like"] = ~df.has_kz & (df.ru_markers >= 2)
df["latin_mix"] = df.has_lat & df.has_cyr
df["latin_only"] = df.has_lat & ~df.has_cyr
df["informal"] = df.emoji | df.elong | df.punct
pct = lambda s: round(100 * s.mean(), 1)
res = {
  "n": len(df),
  "domains": df.domain.value_counts().to_dict(),
  "score_dist_pct": {int(k)+1: round(100*v,1) for k,v in df.label.value_counts(normalize=True).sort_index().items()},
  "words": {"median": float(df.n_words.median()), "p90": float(df.n_words.quantile(.9)), "p99": float(df.n_words.quantile(.99)), "mean": round(float(df.n_words.mean()),1)},
  "pct_with_kazakh_specific_letters": pct(df.has_kz),
  "pct_without_kazakh_specific_letters": pct(df.no_kz_letters),
  "pct_mixed_estimate_kz_letters_plus_ru_marker": pct(df.mixed_est),
  "pct_russian_like_no_kz_letters_2plus_ru_markers": pct(df.ru_like),
  "pct_latin_and_cyrillic_in_same_text": pct(df.latin_mix),
  "pct_latin_only": pct(df.latin_only),
  "pct_informal_emoji_or_elongation_or_repeated_punct": pct(df.informal),
  "pct_emoji": pct(df.emoji), "pct_elongation": pct(df.elong), "pct_repeated_punct": pct(df.punct),
  "pct_exact_duplicate_texts": pct(df.text.str.strip().str.lower().duplicated()),
  "by_domain_mixed_estimate": {k: pct(g.mixed_est) for k,g in df.groupby("domain")},
  "by_domain_no_kz_letters": {k: pct(g.no_kz_letters) for k,g in df.groupby("domain")},
}
random.seed(42)
res["sample_mixed"] = random.sample(df[df.mixed_est].text.str.slice(0,160).tolist(), 30)
res["sample_ru_like"] = random.sample(df[df.ru_like].text.str.slice(0,160).tolist(), 20)
json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)
print(json.dumps({k:v for k,v in res.items() if not k.startswith("sample")}, ensure_ascii=False, indent=1))
