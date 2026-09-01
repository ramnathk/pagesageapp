# Source Catalog

Candidate editions to capture into the corpus, grouped by the **primary text**
they cover. Each row lists which content **layers** that edition supplies.

**Layer codes** (language + type):

| Code       | Meaning                                   |
| ---------- | ----------------------------------------- |
| `sa-mula`  | Sanskrit original verses (root text)      |
| `sa-comm`  | Sanskrit commentary                       |
| `sa-rom`   | Sanskrit in romanized / IAST transliteration |
| `en-trans` | English translation of the verses         |
| `en-comm`  | English commentary / notes                |
| `hi-trans` | Hindi translation of the verses           |
| `hi-comm`  | Hindi commentary                          |

**Status:** 🔵 candidate · 🟡 sourced (files in hand) · 🟢 capturing · ✅ captured

Minimum bar for inclusion: **`sa-mula` + at least one `en-trans`/`en-comm`.**

---

# ⭐ Priority texts

The three texts targeted first for capture.

## Netra Tantra (Mṛtyuñjit)

> One of the 5 principal Trika Tantras. Standardly printed **with Kṣemarāja's
> commentary Netroddyota** (`sa-comm`). Sanskrit mūla + commentary freely
> available (KSTS); Bäumer supplies a modern English translation with
> transliteration of the yoga chapters. Good `sa-mula`+`sa-comm`+`en-trans` stack.

| book_version     | Edition                                    | Layers                          | Status | Source |
| ---------------- | ------------------------------------------ | ------------------------------- | ------ | ------ |
| ksts-1926        | KSTS no. 46, w/ Kṣemarāja's Netroddyota, 1926 | `sa-mula` `sa-comm`          | 🔵     | [Archive (KSTS vol.1)](https://archive.org/details/PrgW_netra-tantra-with-commentary-of-kshemraj-1926-kashmir-sanskrit-texts-series-no.-) |
| baumer-2019      | Bettina Bäumer, *The Yoga of Netra Tantra* (selected ch. w/ Kṣemarāja) | `sa-mula` `sa-rom` `en-trans` `en-comm` | 🔵 | [Amazon](https://www.amazon.com/Yoga-Netra-Tantra-Third-Overcoming/dp/8124609667) · [Academia.edu](https://www.academia.edu/126110425/The_Yoga_of_Netra_Tantra_Third_Eye_and_Overcoming_Death) |
| singh-maheshvar  | Satya Prakash Singh & Swami Maheshvarananda (ch. VII–VIII, subtle yoga) | `sa-mula` `en-trans` | 🔵 | [AbeBooks](https://www.abebooks.com/9788186117354/Srimalinivijayottara-Tantram-Vijnana-Bhairava-Sri-8186117350/plp) |

> Note: Bäumer covers *selected* chapters (yoga/meditation), not the whole
> Tantra; the KSTS edition supplies the complete Sanskrit + commentary spine.

---

## Kālikā Purāṇa

> Composed in Kāmarūpa (Assam), late 9th c. ~1400 pp. First half: Satī/Śiva
> myth, Kāmākhyā; second half: ritual worship of the Goddess. **Verse-wise
> English → clean 1:1 canonical_id.** B.N. Shastri's edition was critically
> established against 4 manuscripts. The full English translation is **freely
> available as plain text on Archive.org** — capturable without OCR.

| book_version        | Edition                                          | Layers                          | Status | Source |
| ------------------- | ------------------------------------------------ | ------------------------------- | ------ | ------ |
| shastri-nag-3vol    | B.N. Shastri, Nag Publishers, 1994, 3 vols — text + translation + notes, versewise, śloka index | `sa-mula` `en-trans` `en-comm` | 🔵 | [Bibliaimpex](https://bibliaimpex.com/index.php?Field=bookcode&String=9788170812302&format=fullpage&p=sr) · [Nag Prakashan](https://www.nagprakashan.com/en/product-page/the-kalikapurana-1) |
| shastri-nag-2008    | B.N. Shastri, Nag Publishers, 2008, ~854 pp — text (Sanskrit+English) + intro + śloka index | `sa-mula` `en-trans` | 🔵 | [Amazon](https://www.amazon.com/Kalika-Purana-Introduction-English-Trans/dp/8170816491) · [Vedic Books](https://www.vedicbooks.net/kalika-purana-sanskrit-text-introduction-translation-english-p-15096.html) |
| shastri-archive     | B.N. Shastri, ed. Surendra Pratap (free full text) — English translation | `en-trans` | 🟡 | [Archive (full text)](https://archive.org/details/QCML_the-kalika-puran-translated-in-english-by-b-n-shastri-edited-by-surendra-pratap-nag-publishers-) |
| samplefiles-local   | Local sample PDF (kalika few pgs)                | `sa-mula`                       | 🟢     | `books/kalikapurana/` |

> Caveat: essentially **one translator (B.N. Shastri)** across editions — less
> cross-*translator* variety than the Kashmir Śaiva texts, but the free Archive
> full-text + verse-wise structure make it the **lowest-friction text to capture
> at scale** once the format is proven.

---

## Śāradā Tilaka Tantra (Lakṣmaṇa Deśikendra)

> Compiled ~800 CE. 25 chapters (1–24 = the 24 Sāṃkhya tattvas; 25 = yoga).
> Classical Sanskrit commentary by **Rāghava Bhaṭṭa** (`sa-comm`). Strong
> multi-edition depth: Sanskrit+Hindi, Avalon's edition, a full "Board of
> Scholars" English translation, plus Bühnemann's scholarly English of Ch. 25.

| book_version       | Edition                                          | Layers                                   | Status | Source |
| ------------------ | ------------------------------------------------ | ---------------------------------------- | ------ | ------ |
| malaviya           | Sudhakar Malaviya (Sanskrit + Hindi)             | `sa-mula` `sa-comm` `hi-trans`           | 🔵     | [Archive](https://archive.org/details/SharadaTilakaTantramIISudhakarMalaviya) · [Sanskrit Books](https://www.sanskritbooks.com/blog/sharada-tilaka-tantram-sudhakar-malaviya-download-free-pdf/) |
| avalon-1933        | Arthur Avalon, Tantrik Texts Series vol. XVI, 1933 (2 parts) | `sa-mula` `sa-comm` `en-comm` | 🔵 | [Amazon](https://www.amazon.com/Sarada-Tilaka-Tantram-Introduction-Arthur-Avalon/dp/8120813383) · [Archive](https://archive.org/details/in.ernet.dli.2015.282765) · [Scribd (pt.1)](https://www.scribd.com/document/572767575/Tantric-Texts-Series-16-Sarada-Tilaka-Tantra-Part-1-Arthur-Avalon-1933) |
| board-of-scholars  | "Board of Scholars" full English translation, Motilal Banarsidass | `sa-mula` `en-trans` `en-comm` | 🔵 | [Motilal](https://www.motilalbanarsidass.com/en-us/products/sarada-tilaka-tantram-english-translation-by-a-board-of-scholars) · [Giri](https://giri.in/products/sarada-tilaka-tantram-english-translation-by-a-board-of-scholars-second-revised-edition) |
| buhnemann-ch25     | Gudrun Bühnemann, new edition + English of Ch. 25 (yoga) | `sa-mula` `en-trans` `en-comm` | 🔵 | [Academia.edu](https://www.academia.edu/11799357/The_%C5%9A%C4%81rad%C4%81tilakatantra_on_Yoga_A_New_Edition_and_Translation_of_Chapter_25) |

> Layer stack achievable: `sa-mula` + Rāghava Bhaṭṭa `sa-comm` + Hindi (Malaviya)
> + English translation (Board of Scholars) + English notes (Avalon). A 5-layer
> showcase rivaling Mahānirvāṇa.

---

# Other candidates

## Mahānirvāṇa Tantra

> Richest layering; sample PDFs already in `sample files/`. Best showcase for
> collate-across-editions.

| book_version        | Edition                                          | Layers                                   | Status | Source |
| ------------------- | ------------------------------------------------ | ---------------------------------------- | ------ | ------ |
| avalon-1913         | Arthur Avalon (Woodroffe), 1913                  | `sa-mula` `en-trans` `en-comm`           | 🔵     | [holybooks PDF](https://www.holybooks.com/wp-content/uploads/Mahanirvana-Tantra.pdf) · [sacred-texts](https://sacred-texts.com/tantra/maha/index.htm) |
| hariharananda       | w/ commentary of Hariharānanda Bhāratī           | `sa-mula` `sa-comm`                       | 🔵     | [Amazon](https://www.amazon.com/Mahanirvana-Tantra-Tantrik-Texts-Hariharananda/dp/9359031798) |
| pushpendra-2009     | Pushpendra Kumar (ed.), 2009, 2 vols             | `sa-mula` `sa-rom` `sa-comm` `en-trans`  | 🔵     | [AbeBooks](https://www.abebooks.com/Mahanirvana-Tantra-Sanskrit-Text-Romanize-Commentary/1456740041/bd) |
| samplefiles-local   | Local sample PDFs (ch1, ch4 eng; ch4 san+hindi)  | `sa-mula` `en-trans` `hi-trans`          | 🟡     | `sample files/` |

---

## Kulārṇava Tantra

> 17 chapters, 2058 verses. Two English-bearing editions to collate.

| book_version        | Edition                                          | Layers                          | Status | Source |
| ------------------- | ------------------------------------------------ | ------------------------------- | ------ | ------ |
| ramkumarrai-1983    | Ram Kumar Rai, Prachya Prakashan, 1983           | `sa-mula` `en-trans` `en-comm`  | 🔵     | [Internet Archive](https://archive.org/details/Kularnava) |
| avalon-pandit       | Avalon / M.P. Pandit / Tārānātha Vidyāratna      | `sa-mula` `en-comm`             | 🔵     | [Amazon](https://www.amazon.com/Kularnava-Tantra-Arthur-Avalon/dp/8120809726) · [holybooks PDF](https://www.holybooks.com/wp-content/uploads/Kularnava-Tantra.pdf) |

---

## Saundarya Laharī

> Śaṅkarācārya, 100 verses. Small, layered, many translations.

| book_version        | Edition                                          | Layers                          | Status | Source |
| ------------------- | ------------------------------------------------ | ------------------------------- | ------ | ------ |
| satyasangananda     | Swami Satyasangananda Saraswati (Bihar Yoga)     | `sa-mula` `en-trans` `en-comm`  | 🔵     | [Bihar Yoga](https://www.biharyoga.net/commentaries.php) |

---

## Tantrāloka

> Abhinavagupta + Jayaratha's viveka. The running example in the corpus. Only
> partial English exists — hard mode, keep for later.

| book_version        | Edition                                          | Layers                                   | Status | Source |
| ------------------- | ------------------------------------------------ | ---------------------------------------- | ------ | ------ |
| sharma-1987         | Dwivedi & Rastogi (eds.), 1987 (reference spine) | `sa-mula` `sa-comm` `hi-trans`           | 🔵     | — |
| gnoli-en            | Raniero Gnoli (partial English)                  | `en-trans`                               | 🔵     | — |

---

## Kashmir Śaiva / Trika texts

> Short, dense verse-texts of Non-dual Kashmir Śaivism. Many have *multiple*
> English translations (Jaideva Singh, Lakshman Joo, Lilian Silburn) —
> excellent collation material. Some free full translations online.

### Śiva Sūtra (Vasugupta)

| book_version     | Edition                                    | Layers                          | Status | Source |
| ---------------- | ------------------------------------------ | ------------------------------- | ------ | ------ |
| jaideva-singh    | Jaideva Singh (w/ Kṣemarāja's vimarśinī)   | `sa-mula` `sa-comm` `en-trans` `en-comm` | 🔵 | [Motilal / MBD](https://en.wikipedia.org/wiki/Kashmir_Shaivism) |
| trikashaivism    | sanskrit-trikashaivism.com (free)          | `sa-mula` `sa-rom` `en-trans`   | 🔵     | [Śiva Sūtras](https://www.sanskrit-trikashaivism.com/en/shiva-sutras-pure-translation-trika-scriptures-non-dual-shaivism-of-kashmir/546) |

### Spanda Kārikā (Vasugupta / Kallaṭa)

| book_version     | Edition                                    | Layers                          | Status | Source |
| ---------------- | ------------------------------------------ | ------------------------------- | ------ | ------ |
| jaideva-singh    | Jaideva Singh                              | `sa-mula` `en-trans` `en-comm`  | 🔵     | [MBD](https://en.wikipedia.org/wiki/Kashmir_Shaivism) |
| lakshmanjoo      | Lakshman Joo (Spanda Sandoha)             | `sa-mula` `en-trans` `en-comm`  | 🔵     | [PDF](http://www.gianfrancobertagni.it/materiali/tantra/Swami%20Lakshmanjoo,%20The%20Mystery%20of%20Vibrationless.%20Vibration%20in%20Kashmir%20Shaivism.%20Vasugupta%E2%80%99s%20Spanda%20Karika%20&%20Kshemaraja%E2%80%99s%20Spanda%20Sandoha.pdf) |
| trikashaivism    | sanskrit-trikashaivism.com (free)          | `sa-mula` `sa-rom` `en-trans`   | 🔵     | [Spanda Kārikās](https://www.sanskrit-trikashaivism.com/en/spanda-karikas-pure-translation-trika-scriptures-non-dual-shaivism-of-kashmir/565) |

### Pratyabhijñāhṛdayam (Kṣemarāja)

| book_version     | Edition                                    | Layers                          | Status | Source |
| ---------------- | ------------------------------------------ | ------------------------------- | ------ | ------ |
| jaideva-singh    | Jaideva Singh                              | `sa-mula` `sa-comm` `en-trans` `en-comm` | 🔵 | [MBD](https://en.wikipedia.org/wiki/Kashmir_Shaivism) |

### Parātrīśikā (+ Vivaraṇa of Abhinavagupta)

| book_version     | Edition                                    | Layers                          | Status | Source |
| ---------------- | ------------------------------------------ | ------------------------------- | ------ | ------ |
| trikashaivism    | sanskrit-trikashaivism.com (free)          | `sa-mula` `sa-comm` `sa-rom` `en-trans` | 🔵 | [Parātrīśikā Vivaraṇa](https://www.sanskrit-trikashaivism.com/en/paratrishika-vivarana-introduction-trika-scriptures-non-dual-shaivism-of-kashmir/540) |

### Mālinīvijayottara Tantra

> Per Abhinavagupta, the most important of the 64 non-dual Tantras.

| book_version     | Edition                                    | Layers                          | Status | Source |
| ---------------- | ------------------------------------------ | ------------------------------- | ------ | ------ |
| singh-maheshvar  | Satya Prakash Singh & Swami Maheshvarananda (selected ch.) | `sa-mula` `en-trans` | 🔵 | [Amazon](https://www.amazon.com/Srimalinivijayottara-Bhairava-Svacchanda-Translation-Selected/dp/8186117350) |
| trikashaivism    | sanskrit-trikashaivism.com (free)          | `sa-mula` `sa-rom` `en-trans`   | 🔵     | [MVT ch.1](https://www.sanskrit-trikashaivism.com/en/malinivijayottaratantra-chapter-1-trika-scriptures-non-dual-shaivism-of-kashmir/829) |

### Svacchanda Tantra

| book_version     | Edition                                    | Layers                          | Status | Source |
| ---------------- | ------------------------------------------ | ------------------------------- | ------ | ------ |
| kaul-ksts        | Madhusudan Kaul Shastri (ed.), KSTS, w/ Kṣemarāja's Uddyota | `sa-mula` `sa-comm` | 🔵 | [Archive (KSTS)](https://archive.org/stream/swacchandatantra01ksemuoft/swacchandatantra01ksemuoft_djvu.txt) · [Scribd](https://www.scribd.com/document/63390105/The-Svachchhanda-Tantra-With-the-commentary-of-Kshemaraja) |
| singh-maheshvar  | Satya Prakash Singh & Swami Maheshvarananda (ch. VII, prāṇa) | `sa-mula` `en-trans` | 🔵 | [AbeBooks](https://www.abebooks.com/9788186117354/Srimalinivijayottara-Tantram-Vijnana-Bhairava-Sri-8186117350/plp) |

---

## Śākta texts

### Devī Māhātmya (Durgā Saptaśatī)

> 700 verses, 13 chapters; part of Mārkaṇḍeya Purāṇa. Bhāskararāya's Guptavatī
> commentary + several English translations.

| book_version     | Edition                                    | Layers                          | Status | Source |
| ---------------- | ------------------------------------------ | ------------------------------- | ------ | ------ |
| bhaskararaya     | w/ Guptavatī commentary of Bhāskararāya    | `sa-mula` `sa-comm`             | 🔵     | [Wikipedia](https://en.wikipedia.org/wiki/Durga_Saptashati) |
| coburn-en        | Thomas B. Coburn (Encountering the Goddess)| `sa-mula` `en-trans` `en-comm`  | 🔵     | [Wikipedia](https://en.wikipedia.org/wiki/Durga_Saptashati) |

### Lalitā Sahasranāma

| book_version     | Edition                                    | Layers                          | Status | Source |
| ---------------- | ------------------------------------------ | ------------------------------- | ------ | ------ |
| bhaskararaya     | w/ Saubhāgyabhāskara commentary of Bhāskararāya (1728) | `sa-mula` `sa-comm` | 🔵 | [Wikipedia](https://en.wikipedia.org/wiki/Lalita_Sahasranama) |
| sanskritdocs     | sanskritdocuments.org (transliterated)     | `sa-mula` `sa-rom`              | 🔵     | [Sanskrit Documents](https://sanskritdocuments.org/itrans/lalita/) |

### Tripurā Rahasya

| book_version     | Edition                                    | Layers                          | Status | Source |
| ---------------- | ------------------------------------------ | ------------------------------- | ------ | ------ |
| ramanasramam     | Munagala Venkataramaiah / Ramanasramam (Jnana Khanda) | `sa-mula` `en-trans` | 🔵 | [Tripura Sundari](https://en.wikipedia.org/wiki/Tripura_Sundari) |

---

## General repositories

- **GRETIL** — Göttingen Register of Electronic Texts in Indian Languages;
  plain-text / TEI Sanskrit e-texts (CC BY). Good for `sa-mula` capture without
  OCR. [indology.info archive](https://indology.info/virtual-e-text-archive-of-indic-texts/)
- **Internet Archive — Avalon Tantric Texts Series** —
  [collection](https://archive.org/details/Tantric_Texts_Series_Edited_by_Arthur_Avalon_John_Woodroffe)
