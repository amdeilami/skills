# Persian diacritics — detailed conventions

Sources: the Persian Academy's orthography guide *دستور خطّ فارسی* (فرهنگستان زبان و ادب فارسی, 2nd ed., 3rd printing 1404/2025), Iranian teaching-text practice, and tests against espeak-ng (the phonemizer inside Piper TTS).

Contents
1. The marks
2. Letters that already spell vowels
3. Ezafe
4. Tashdid and tanvin
5. Hamza
6. Morphology cheat-sheet
7. Arabic loanword patterns
8. Frequent words and pitfalls
9. Poetry and classical text
10. Colloquial text
11. Text-to-speech notes

## 1. The marks

| Mark | Unicode | Persian name | Sound | Example |
|---|---|---|---|---|
| ـَ | U+064E | زبر / فتحه | a | دَر |
| ـِ | U+0650 | زیر / کسره | e | دِل |
| ـُ | U+064F | پیش / ضمه | o | گُل |
| ـْ | U+0652 | سکون / جزم | no vowel | نَفْس |
| ـّ | U+0651 | تشدید | doubled consonant | مُعَلِّم |
| ـاً | U+064B on alef | تنوین نصب | -an | حَتماً |
| ـٌ ـٍ | U+064C, U+064D | تنوین رفع / جرّ | -on, -en (Arabic phrases only) | مُضافٌ‌اِلَیه، بِعِبارَةٍ اُخریٰ |
| ۀ | U+06C0 (or ه + U+0654 «هٔ») | یای کوتاه / همزۀ اضافه | -ye (ezafe after silent ه) | خانۀ من |
| ـٰ | U+0670 | الف مقصوره / الف کوچک | ā | موسیٰ، حَتّیٰ |

The Academy: «مصوّت‌های ـَ ، ـِ ، ـُ معمولاً در خط منعکس نمی‌شوند... گاه استفاده نکردن از نشانۀ این مصوّت‌ها در خط باعث ابهام یا اشتباه می‌شود... در چنین مواردی صورت نوشتاری باید روشن و خوانا و با حرکت‌گذاری باشد» — vowel marks are not normally written; where their absence causes ambiguity, the text should carry them (its examples: مِثْل، مَثَل، مُثُل؛ مَلِک، مَلَک، مُلْک، مِلْک؛ سیر، سِیَر، سِیْر). This skill writes them for most words because the reader asked for help pronouncing.

## 2. Letters that already spell vowels

- **ا** inside or at the end of a word is /ā/: no mark on it or before it (کار، بابا). At the start of a word it is only a seat for the vowel: اَبر (abr), اِسم (esm), اُمید (omid); before ی/و it starts a long vowel: ایران (irān), او (u) — no mark.
- **آ** is /ā/ (initial or medial): آب، قُرآن — no mark.
- **و** is /u/ after a consonant (روز، دور), /o/ in a few words (تو، دو، چو، خود، خوردَن, and the suffix ـو), /v/ before a vowel or at the start (وَرزِش، وَقت، دیوار), silent after خ in «خوا / خوی» (خواهَر، خواب، خویش). Diphthong /ow/: pish + و with sokun (رُوْشَن، نُوْروز، دُوْلَت; many speakers say rošan, dolat — both readings exist).
- **ی** is /i/ after a consonant (بیمار، کی = ki "who"), /y/ before a vowel or at the start (یِک، یار، سِیَر), /ā/ as alef maqsura in Arabic words (موسیٰ، عیسیٰ، حَتّیٰ, also written plain). Diphthong /ey/: zir + ی with sokun (خِیْلی، سِیْر، کِیْ = key "when").
- **ه** at the end of a word after a consonant is usually silent and spells /e/ (خانه، بَچّه، که، چه) — no mark on it, none on the letter before it. It is pronounced /h/ in ماه، راه، کوه، شاه، گِرِه، فَرماندِه، بازدِه، مُتَوَجِّه (the Academy's examples). When unsure, run `lookup`.
- Long vowels and silent letters never carry short-vowel marks.

## 3. Ezafe

The ezafe (کسرۀ اضافه) links a noun to its adjective, its possessor, or a following noun: کِتابِ خوب، خانۀ مَن، شَهرِ تِهران، پِدَرِ عَلی. It is pronounced -e after consonants and -ye after vowels. Plain Persian never writes it, so it is the most useful mark you add.

How to write it (Academy 1404 rules, plus teaching practice):

| Word ends in | Write | Examples |
|---|---|---|
| a consonant | zir on the last letter | دوستِ صَمیمی، دَرِ باغ |
| silent ه | ۀ (or هٔ) | بَرنامۀ روزانه، رانَندۀ ماهِر، نامۀ مَن |
| pronounced ه | zir | گِرِهِ کور، فَرماندِهِ سِپاه، مُتَوَجِّهِ موضوع |
| ا or و (long vowel) | the linking ی, no mark | صِدای او، دانِشجوی خوب، روی میز، خُدای بُزُرگ |
| ی /i/ | zir on ی | کِشتیِ بُزُرگ، ماهیِ قِرمِز، قَدیمیِ |
| hamza | zir (Academy: optional) | مَنشَأِ حَیات |
| و /o/ (رهرو، پرتو، جلو) | zir on و, or linking ی if pronounced -ye | پَرتُوِ آفتاب / پَرتُوی آفتاب |

When there is no ezafe:
- the last word of a noun phrase, and a noun directly before a verb or a preposition that isn't linked to it (کِتاب را خَریدَم);
- the indefinite ی (کِتابی خَریدَم = "I bought a book"): no mark — don't confuse it with the ezafe ی after vowels;
- compounds whose ezafe has dropped, written with a half-space (Academy: آب‌لیمو، تُخم‌مُرغ، سیب‌زَمینی، صاحِب‌نَظَر، دَست‌کَم);
- after the object marker را, and between a verb and its object.

Chains link every member: کِتابِ تاریخِ ایرانِ باستان. Prepositional nouns take the ezafe too: زیرِ، پُشتِ، کِنارِ، دَرونِ; بَرای، روی، جُلوی already end in the linking ی (no mark); بَعد اَز and قَبل اَز have none.

## 4. Tashdid and tanvin

- Academy: tashdid is required only where its absence makes a homograph ambiguous (بنا/بَنّا، معین/مُعَیَّن، کره/کُرّه), «در متون آموزشی برای نوآموزان و غیرفارسی‌زبانان ... گذاشتنِ تشدید در همۀ موارد ضروری است». This skill writes every tashdid: اَوَّل، بَچّه، مُعَلِّم، حَتّیٰ، اَمّا، تَشَکُّر، مُتَشَکِّرَم، سَیِّد، خُصوصیَّت.
- Tanvin is written wherever it is pronounced (Academy: mandatory in all texts), always as «اً» in Persian words: اَبَداً، تَقریباً، مَثَلاً، مَعمولاً، فوراً، واقِعاً. Words ending in hamza: اِبتِدائاً، جُزئاً. Arabic tāʾ marbūṭa becomes ت before it: حَقیقَتاً، نِسبَتاً، نَتیجَتاً. Tanvin of rafʿ/jarr (ـٌ ـٍ) appears only in fixed Arabic phrases.
- If the input spells such a word without the tanvin (واقعا), add the mark on the alef: واقِعاً — that is a mark, not a letter change.

## 5. Hamza

The seat follows the neighbouring vowel; mark the vowels around it as usual: مَسئَله، سُؤال، مُؤمِن، تَأثیر، رَئیس، جُزء، اِنشاء. Medial ئ before a vowel letter carries no extra mark (پاییز is spelled with ی today).

## 6. Morphology cheat-sheet

Verbs (present stem رو، past stem رفت):
- می‌ /mi/ — no mark: می‌رَوَم، می‌رَفتیم. نمی‌ /nemi/: نِمی‌رَوَد.
- subjunctive/imperative بـ /be/: بِرَوَم، بِخوانید; before a syllable with /o/ the spoken standard is /bo/: بُکُن، بُخور، بُگو — both are heard; prefer /be/ in formal prose, /bo/ in dialogue.
- negative نـ /na/ (/ne/ before می‌): نَرَفت، نَخورید، نِمی‌خواهَم؛ before alef-initial stems it is نَیـ: نَیامَد.
- endings: ـَم ـی ـَد ـیم ـید ـَند (present: می‌رَوَد; past 3sg has none: رَفت). After a silent ه they are written with a half-space and alef: رَفته‌اَم، رَفته‌ای، رَفته‌اَست، رَفته‌اَند.
- infinitive ـَن: رَفتَن، خوردَن، گُفتَن، کَردَن، شُدَن، دیدَن.
- past participle ـه: رَفته، دیده.
Nouns and adjectives:
- plural ـها /hā/ and ـان /ān/: no mark (کِتاب‌ها، دُختَران); Arabic plural ـات: اِطِّلاعات.
- possessive suffixes after consonants: ـَم ـَت ـَش ـِمان ـِتان ـِشان (کِتابَم، کِتابِمان); after vowels: ـیَم ـیَت ـیَش ـیِمان (صِدایَم); after silent ه: ‌اَم ‌اَت ‌اَش (خانه‌اَم).
- comparative ـتَر، superlative ـتَرین: بُزُرگ‌تَر، بِهتَرین.
- the copula: اَست (ast), هَست، نیست؛ contracted ـست after vowels (کجاست).

## 7. Arabic loanword patterns

Many Persian words are Arabic and keep regular vowel patterns:
- فاعِل: عالِم، کاتِب، حاکِم، ناظِر
- مَفعول: مَعروف، مَشهور، مَجبور، مَوضوع
- مُفَعِّل / مُفَعَّل: مُعَلِّم، مُدَرِّس / مُعَیَّن، مُقَدَّس
- مُفعِل / مُفعَل: مُسلِم، مُدیر / مُرسَل
- تَفعیل: تَعریف، تَشکیل، تَصمیم
- تَفَعُّل: تَشَکُّر، تَوَجُّه، تَصَوُّر
- اِفعال: اِحساس، اِرسال، اِعلام
- اِفتِعال: اِجتِماع، اِحتِمال، اِنتِخاب
- اِستِفعال: اِستِفاده، اِستِقبال، اِستِخدام
- مَفعِل / مَفعَل: مَدرِسه، مَنزِل، مَسجِد، مَکتَب
- فَعیل: جَدید، قَدیم، کَریم
- adverbs in اً: مَثَلاً، مَعمولاً، تَقریباً
Arabic words used unchanged keep Arabic spelling rules (Academy): اَصلاً، اِلیٰ، بِالقُوِّه، حَتّیٰ، موسیٰ.

## 8. Frequent words and pitfalls

Readings that dictionaries or quick guesses get wrong (standard formal pronunciation):
- رَفتَن / رَفتیم / رَفتَند (raftan — the dictionary's "roftim" is colloquial)
- شُد، شُدَن (šod), کَرد، کَردَن، گُفت، گُفتَن، خورد (xord: و spells o, no mark)
- اِمروز، اِمشَب، اِمسال (em-), دیروز (no mark), فَردا
- اَز، دَر ("in"; دُر "pearl" is rare), بَر، بَرای، اَگَر، مَگَر، هَم، هَمه، هَنوز
- چِرا، چِه، چِگونه، کُجا، کِیْ (key, "when"), کی (ki, "who")
- وَلی، اَمّا، اَلبَتّه، یَعنی، زیرا، چون (čun)
- خِیْلی، کَمی، بیشتَر، کَمتَر
- جَوان، پیر، زِندِگی، کودَک، کودَکی، بَچّه، پِدَر، مادَر، بَرادَر، خواهَر
- است = اَست (not "est" in formal reading)
- و: /va/ in formal reading, /o/ in fast speech — leave it unmarked unless the user wants وَ
- Homographs to read by context (a few of 285 in the bundled list): کَرَم/کِرم/کِرِم، مَلِک/مُلک/مِلک/مَلَک، گُل/گِل، مُهر/مِهر، شُکر/شِکَر، تَرک/تُرک/تَرَک، مَرد/مُرد، سَر/سِر/سُر/سِرّ، کُشتی/کَشتی/کِشتی، بَنّا/بَنا، بُرد/بَرد/بُرَد/بَرَد، گِرد/گَرد، کُرد/کَرد، بِه/بَه/به. Run `lookup` for the full list of readings.

## 9. Poetry and classical text

- Keep classical words in their classical reading: زِ (ze, "from"), چو (čo, "like/when"), اَر / گَر (ar, gar, "if"), هَمی (hami), بُوَد (bovad), نَبُوَد، شَوَد.
- The meter can require an ezafe or a vowel that prose would drop (and vice versa); follow the meter when you know it.
- In the classical register some words differ from modern speech: گُوْهَر (gowhar), دِگَر (degar), شِکَر/شَکَر — prefer the reading the poem's rhyme confirms.
- Quotations from Arabic (verses, phrases) follow Arabic vocalization fully.

## 10. Colloquial text

If the text is written as spoken (میخوام، رفتم خونه، چیکار میکنی), vocalize the spoken forms: می‌خوام (mixām), رَفتَم خونه، چیکار می‌کُنی — don't "correct" it to formal Persian, and don't change the spelling to add half-spaces.

## 11. Text-to-speech notes

Tested with espeak-ng (Piper TTS phonemizer), Persian voice. Marks are honored, but its rules are tuned for unmarked text:

| Input | Read as | Note |
|---|---|---|
| کرم / کِرم / کَرَم / کِرِم | karam / kerm / karam / kerem | vowel marks are honored |
| کتاب من / کِتابِ مَن | ketāb man / ketābe man | ezafe only when marked |
| خانه من / خانۀ من / خانهٔ من | xāne man / xāneye man / xāneye man | both ezafe spellings work |
| مدرسه / مَدرِسه | madrese / madres | marks inside a silent-ه word drop its final vowel |
| همۀ دوستان / هَمۀ دوستان | hameye / ham | same for words carrying ۀ |
| صدای او / صِدای او / صِدایِ او | sedāye / sedāy / sedāye | a marked word loses espeak's automatic ezafe |
| دانشجویِ خوب | dāneshjuyee | zir on a linking ی after و doubles the vowel |
| دوران / دُوْران | dorān / dovrān | pish before و is read "ov" |
| از / اَز | az / āz | a vowel on initial alef is lengthened |
| نیمکت / نیمکَت / نیمْکَت | nimkat / nimakat / nimkat | an unmarked consonant before a consonant gets a stray "a"; sokun fixes it |
| مُعَلِّم, shadda then kasra / kasra then shadda | moʔallem / moʔale-"tashdid"-m | mark order matters |
| حتماً / موسیٰ / خِیْلی | hatman / musā / xeyli | tanvin, small alef and /ey/ work |

`farsi_diacritics.py tts` applies all of this: it strips marks from words ending in silent ه, ۀ or a linking ی and from initial alef, removes pish/sokun around /ow/, adds sokun inside words that keep marks, and orders shadda first. Unicode NFC/NFKC normalization reorders a vowel before a shadda (canonical combining classes), so never normalize text after preparing it for TTS.
