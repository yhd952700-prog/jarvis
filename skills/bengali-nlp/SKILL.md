---
name: bengali-nlp
description: "Bengali (Bangla) text processing patterns including Unicode normalization, script detection, tokenization, conjunct handling, and Bangla-specific NLP best practices for AI applications."
version: 1.0.0
author: Affaan Mustafa
license: MIT
source_tier: third_party
category: development
capabilities: []
allowed-tools: []
metadata:
  upstream_repo: "affaan-m/ECC"
  upstream_commit: 88e768f5966094ce7ee163d205ce61c0a566ae31
  upstream_path: skills/bengali-nlp/SKILL.md
  extraction: 'SKILL.md only; scripts/hooks/host references stripped; see skills/NOTICE.md'
---

# Bengali (Bangla) NLP Patterns

Best practices for processing, storing, and displaying Bengali text in software applications and AI systems.

## When to Activate

- Working with Bengali/Bangla text data
- Building apps targeting Bengali-speaking users
- Processing NCTB (National Curriculum and Textbook Board) educational content
- Implementing Bengali search, autocomplete, or text input
- Training or fine-tuning LLMs on Bengali data
- Building Bengali chatbots or conversational AI
- Handling mixed Bengali-English (Banglish) text

## Bengali Unicode and Script Handling

### Unicode Range

Bengali script occupies U+0980–U+09FF. Key character classes:

```
U+0981–U+0983  Chandrabindu, Anusvara, Visarga
U+0985–U+0994  Independent vowels (অ আ ই ঈ উ ঊ ঋ ঌ এ ঐ ও ঔ)
U+0995–U+09B0  Consonants (ক–র)
U+09B2         ল
U+09B6–U+09B9  শ ষ স হ
U+09DC, U+09DD, U+09DF  Additional consonants (ড়, ঢ়, য়)
U+09BC         Nukta
U+09BE–U+09C8  Dependent vowel signs (কার): া ি ী ু ূ ৃ ে ৈ
U+09CB–U+09CC  Dependent vowel signs: ো ৌ
U+09CD         Hasanta (virama) — forms conjuncts
U+09CE         Khanda Ta (ৎ)
U+09D7         AU length mark
U+09E0–U+09E3  Extended vowels
U+09E6–U+09EF  Bengali digits: ০১২৩৪৫৬৭৮৯
U+09F0–U+09F1  Assamese letters: ৰ (ra with middle diagonal), ৱ (ra with lower diagonal)
U+09F2–U+09F3  Rupee mark ৲ and rupee sign ৳
U+09F4–U+09F9  Historic currency numerators ৴ ৵ ৶ ৷ ৸ and denominator ৹
U+09FA         Isshar ৺
```

### Normalization

Always normalize Bengali text to NFC before comparison, storage, or search:

```python
import unicodedata

def normalize_bangla(text: str) -> str:
    """Normalize Bengali text to NFC form."""
    return unicodedata.normalize("NFC", text)

# NFC composes characters: base + combining marks -> precomposed
text_nfd = "ক\u09C7\u09BE"  # decomposed form of "কো"
text_nfc = normalize_bangla(text_nfd)
assert text_nfc == "কো"
assert text_nfc == normalize_bangla(text_nfc)  # idempotent
```

```javascript
// JavaScript
function normalizeBangla(text) {
  return text.normalize('NFC');
}
```

### Conjunct Consonants (যুক্তবর্ণ)

Bengali conjuncts are formed with Hasanta (্) between consonants:

```
ক + ্ + ষ = ক্ষ (ksha)
স + ্ + ত = স্ত (sta)
ন + ্ + ত + ্ + র = ন্ত্র (ntra)
```

**Never split strings in the middle of a conjunct.** Use grapheme cluster boundaries:

```python
import regex  # pip install regex

def grapheme_length(text: str) -> int:
    """Count user-perceived characters (grapheme clusters)."""
    return len(regex.findall(r"\X", text))

# "ক্ষ" is 1 grapheme but 3 code points (ক + ্ + ষ)
assert grapheme_length("ক্ষ") == 1
assert len("ক্ষ") == 3  # code point count — wrong for display
```

```javascript
// JavaScript — use Intl.Segmenter for grapheme-safe operations
function graphemeLength(text) {
  const segmenter = new Intl.Segmenter('bn', { granularity: 'grapheme' });
  return [...segmenter.segment(text)].length;
}
```

### Bengali Digits

Handle both Bengali (০-৯) and ASCII (0-9) digits:

```python
BANGLA_DIGITS = "০১২৩৪৫৬৭৮৯"
ASCII_DIGITS = "0123456789"

def bangla_to_ascii_digits(text: str) -> str:
    table = str.maketrans(BANGLA_DIGITS, ASCII_DIGITS)
    return text.translate(table)

def ascii_to_bangla_digits(text: str) -> str:
    table = str.maketrans(ASCII_DIGITS, BANGLA_DIGITS)
    return text.translate(table)
```

## Tokenization

### Word Boundary Detection

Bengali uses spaces between words, but compound words and postpositions can complicate tokenization:

```python
import re

def tokenize_bangla(text: str) -> list[str]:
    """Basic Bengali tokenizer — split on whitespace and punctuation."""
    # Remove Bengali and ASCII punctuation, but preserve decimal points
    text = re.sub(r'(?<!\d)\.|\.(?!\d)|[।,;:!?\-\'"()\[\]{}]', ' ', text)
    return [token for token in text.split() if token]

# For production, use a trained tokenizer:
# - bnlp (pip install bnlp_toolkit)
# - stanza with Bengali model
# - spaCy with Bengali pipeline
```

### Using bnlp Toolkit

```python
from bnlp import NLTKTokenizer

tokenizer = NLTKTokenizer()
tokens = tokenizer.word_tokenize("আমি বাংলায় গান গাই।")
# ['আমি', 'বাংলায়', 'গান', 'গাই', '।']
```

### Handling Postpositions and Case Markers

Bengali postpositions attach to nouns. Tokenizers should be aware of common suffixes:

```
-এর (possessive), -তে (locative), -কে (accusative)
-র (possessive after vowel), -য় (locative variant)
```


Continued in references/overflow.md.
