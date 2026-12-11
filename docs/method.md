# Method: what each step does, and why it is the default

Every default below was chosen by an experiment on the 244 theses and dissertations of the Graduate Program in
Nanosciences (PPGNano) of Universidade Franciscana, run in December 2026 on one machine (Intel i7-13700, NVIDIA RTX
A4000 16 GB). Each section gives what the step uses, the result that made it the default, how it compares with the
earlier modeling study (Cardoso et al., 2026b), and what can be changed in configuration. The numbers are what was
measured; [benchmark.md](benchmark.md) describes how to measure them again.

Versão em português: [method.pt-BR.md](method.pt-BR.md).

## 1. Text of the works

**Uses.** Each work's PDFs are read page by page (PDFium, then pypdf for pages PDFium returns broken); the final
version is chosen by file name and completeness; the resumo, abstract, introduction and conclusion are cut from the
PDF outline, the printed table of contents or heading patterns. The English abstract comes from the metadata, or
from the PDF.

**Why.** On the 244 works the introduction was found in 244 and the conclusion in 243 (the missing one is a partial
version), checked against DSpace's own text of each PDF and by reading 30 works by eye.

**Works with only a partial version are left out of the text analyses.** Twelve works have only a partial version
on TEDE (nine are embargoed until 2027–2028). Including them was tested with criteria fixed before the run: the
profile of one failed, the application evidence fell to 64%, and the run's silhouette (0.052) and its agreement with
the model without them (ARI 0.802) fell below the variation between seeds. They keep their metadata in every count.

## 2. Embeddings

**Uses.** BGE-M3 (Chen et al., 2024) for the English title, abstract and keywords and for the profiles; SPECTER2
(Singh et al., 2023) on the bare English abstract, as the space where topic separation is measured (silhouette);
multilingual-e5-large-instruct (Wang et al., 2024) with an instruction that asks for the research theme. Each model
is pinned to a revision. On a GPU the encoders run in half precision; on a CPU in full precision, which is 3.6 times
faster there (64 texts: 174 s against 49 s).

## 3. Research-theme profile by an LLM

**Uses.** In one call, the LLM reads the title, keywords, English abstract, resumo, introduction and conclusion
(about 4,400 tokens per work, at most 10,400) and writes, in JSON: the research problem, the main nanosystem (10
classes) and application (12 classes), the methods used (8 flags), the main findings and keywords, each field after
a quote copied from the text. A field whose quote is not found in the work is left out of the text the topic models
read. Default model: Qwen3-14B on Ollama, reasoning on, temperature 0.

**Why these settings.** On a 20-work sample stratified by degree and period, three settings were compared with a
larger reference model under criteria fixed before the run:

| Setting | Valid JSON | Evidence found | Kappa nanosystem / application with the reference |
|---|---|---|---|
| Reasoning off, temperature 0 | 100% | 93.0% | 0.93 / 0.75 |
| **Reasoning on, temperature 0** | 100% | **94.0%** | **1.00 / 1.00** |
| Reasoning on, temperature 0.5–0.7 | 100% | 92.7–94.0% | 0.87–1.00 / 0.83–0.91 |

**Why this context.** Four ways to give the work to the model were compared on the same sample:

| Context | Evidence found | Kappa with the reference | Seconds per work |
|---|---|---|---|
| **Resumo, abstract, introduction and conclusion in one call** | **95.0%** | **1.00 / 1.00** | **31** |
| One call per section, then a merge | 72.6% | 1.00 / 0.90 | 229 |
| Passages retrieved per field | 93.0% | 0.87 / 0.91 | 33 |
| Body cut to a 32K window | 90.0% | 1.00 / 0.73 | 51 |

**Is a local 14B model good enough?** On all 232 works, against DeepSeek V4.1 Flash (a much larger model, same
prompt): the same nanosystem in 87.1% and the same application in 85.8% of the works, kappa 0.851 and 0.822, at the
level two models reached in the earlier study (0.853 and 0.730). So the local model is the default, and the whole run
can be repeated on one machine; `LLM_PROVIDER=deepseek` or `openai_compatible` runs the same prompt through an API
(on a machine without a GPU, for example). On the CPU test with DeepSeek as the primary model, 228 of 232 profiles
were valid; the 4 others wrote `summary` where the schema asks `value`, since that API's JSON mode does not enforce
the schema. `LLM_FALLBACK` asks a second provider whenever the primary one's answer fails validation.

## 4. Topic model and the number of topics

**Default.** BERTopic (Grootendorst, 2022) on the profiles: e5 instruction vectors, UMAP (McInnes et al., 2018) with
15 neighbours, 5 dimensions and cosine, then k-means with 10 starts; the 25 words of each topic from a shared
vocabulary (spaCy lemmas of nouns, proper nouns and adjectives, tokens in at least 2 works and at most half). K runs
from 5 to 30 with seeds 0 to 4; the setting chosen is the one with the highest mean NPMI among those with diversity
of at least 0.7 and at least 5 effective topics, and its run is the medoid seed (the one that agrees most with the
others).

**The comparison.** 530 runs: five methods (NMF, LDA, BERTopic with k-means on BGE-M3, BERTopic with HDBSCAN, BERTopic
with k-means on e5), three texts (English abstract, Portuguese full text, LLM profile), the whole K range and five
seeds, each with the same measures. The earlier study's model, NMF with K=10 on the English abstracts, was first
reproduced exactly on this code (same assignments, AMI 1.000, and all 50 measures equal over the five seeds), so it
is one point of the same comparison. The setting each method gets by the rule, mean of five seeds:

| Text | Method | K | NPMI | C_V | Diversity | Silhouette | Supervisor AMI | Stability |
|---|---|---|---|---|---|---|---|---|
| Abstract | **NMF (earlier study)** | 10 | 0.126 | 0.678 | 0.868 | 0.058 | **0.351** | 1.000 |
| Full text | NMF | 30 | 0.115 | 0.744 | 0.831 | 0.022 | 0.282 | 0.768 |
| Profile | **BERTopic k-means, e5** | 12 | 0.115 | 0.749 | 0.804 | **0.079** | 0.248 | **0.887** |
| Profile | NMF | 20 | **0.191** | **0.812** | 0.740 | 0.022 | 0.277 | 0.821 |
| Profile | BERTopic HDBSCAN | min. 4 | 0.123 | 0.717 | 0.832 | 0.042 | 0.254 | 0.724 |
| Profile | BERTopic k-means, BGE-M3 | 20 | 0.130 | 0.712 | 0.722 | 0.016 | 0.301 | 0.747 |
| Profile | LDA | 8 | 0.032 | 0.619 | 0.734 | 0.002 | 0.195 | 0.191 |

Coherence (NPMI, C_V) is not compared across texts: the profile has a vocabulary of 722 tokens and repeats the
class names, which makes words co-occur by construction.

**For the default.**
- An independent check: each work is reassigned from the topic labels by the LLM (section 5). With the default
  model, 0.81 of the works go back to their own topic (kappa 0.79); with the earlier study's NMF K=10, 0.62 (kappa
  0.58) with its LLM labels and 0.67 with a larger model's labels.
- The highest stability between seeds on the profile (0.887) and a higher silhouette (0.079 against 0.058).
- The best mean rank on the profile over all the measures, though by a small margin (2.39 against 2.44 for NMF with
  K=20).

**Against, and kept in view.**
- By the coherence rule alone, NMF wins on every text, the profile included (NPMI 0.191 against 0.115).
- Agreement with the supervisors is lower (AMI 0.248 against 0.351 for NMF on abstracts).
- On the CPU test, with profiles written by DeepSeek instead of Qwen, BERTopic with BGE-M3 and BERTopic with HDBSCAN
  tied first by mean rank (2.44) and the e5 variant came third (2.61); its reassignment fell to 0.68 (kappa 0.65).

**Change it.** `TOPIC_TEXT` (`profile` or `abstract`), `TOPIC_METHOD` (`bertopic`, `nmf`, `lda`),
`TOPIC_CLUSTERING` (`kmeans`, `hdbscan`) and `TOPIC_EMBEDDING` (`e5-instruct`, `bge-m3`); the `topics` job takes the
same names as parameters for one run. NMF on the abstracts reproduces the earlier study.

## 5. Labels and the reassignment check

**Labels.** Topic codes are ordered by size (T01 the largest). The LLM reads the 10 top terms and the titles of the
15 works nearest to the topic's centre and writes a label in Portuguese and English, in sentence case and at most 8
words; a label that breaks these rules is asked again with another seed, up to three times. A person can edit any
label; the LLM's text is kept beside it, and the dashboard marks LLM labels as AI-generated.

**Reassignment.** The LLM reads each work's title and abstract and the run's numbered labels and picks one. Accuracy,
Cohen's kappa, AMI and the recall of each topic measure whether the labels describe their topics. In the earlier
study's model, two raters of different sizes agreed with each other (kappa 0.81 to 0.83), so the measure reflects
the labels more than the rater.

## 6. Facets

The nanosystem, application and methods of each work are read from its profile, each with its quote. Against
DeepSeek on all 232 works: kappa 0.851 (nanosystem) and 0.822 (application). The facets add an axis the topics do not
give: their AMI with the topics is 0.43 and 0.30 on the earlier study's model. The methods are the weakest facet
(kappa per method from 0.22, data analysis, to 0.88, in vivo).

## 7. Research lines

Each work's line is the one the CAPES catalogue of theses and dissertations records. For works the catalogue does
not list yet (2025 onwards) or marks "NÃO INFORMADO", the LLM picks a line, or none, without seeing the catalogue,
the supervisor or the topic. Against the catalogue on 244 works, with criteria fixed in advance:

| Method | Accuracy | Kappa |
|---|---|---|
| **LLM** | **0.829** | **0.584** |
| e5 similarity between the work and the line's name | 0.796 | 0.349 |
| Always the most common line | 0.727 | 0 |

Only the LLM passed the fixed threshold (kappa ≥ 0.40); the dashboard shows which lines came from it.

## 8. OpenAlex topics

**Uses.** OpenAlex's topic classifier v2 (Qwen3-8B with a linear head over 4,516 topics), run locally in 8 bits on
a GPU (about 9 GB), or the OpenAlex API (`OPENALEX_ROUTE=api`, US$ 0.01 a work).

**Why.** Three local runs gave the same primary topic for every work; the local primary topic equals the one the API
serves for 97.5% of the works (238 of 244), and the API's is in the local top three for all 244.

## 9. Sustainable Development Goals

OpenAlex's SDG classifier v1.0.0 runs locally: a Qwen3-Embedding-0.6B vector of the title and abstract through the
release's calibrated head. On the classifier's own test set, vectors computed here reach F1 0.694 against 0.704 with
the vectors OpenAlex serves (published: 0.702). Three runs on the GPU, each in its own process, gave identical scores;
the dashboard shows goals with a score of at least 0.5.

## 10. Related world literature

For each topic and each work, candidates come from three OpenAlex sources (the topic's footprint, keyword search and
semantic search; articles and reviews of 2008–2025 with an abstract) and are scored as 0.5·cosine (BGE-M3) +
0.3·BM25 (Robertson and Zaragoza, 2009) + 0.2·shared OpenAlex topics. On 22 queries held out from tuning, judged
blind: precision at 10 of 0.955 for this score, 0.936 for cosine alone, 0.895 for OpenAlex's semantic search and
0.864 for BM25 alone (the score is significantly better than BM25, p = 0.011).

`LITERATURE_MAX_TOKENS` (default 512) sets how much of each article BGE-M3 reads; 256 halves the encoding time on a
CPU and changes the ranking a little.

## 11. CPU or GPU

The same code runs on both; `.env` decides ([cpu_gpu.md](cpu_gpu.md)). The encoders are the steps that need a GPU
most: on the CPU test the embeddings took 30 min against 1 min, and the related literature 260 min against 25 min.
The LLM steps through an API are faster on a CPU machine than the local model on the GPU, and cost money instead
([costs.md](costs.md)).

## References

- CARDOSO, L. B. *et al.* Automated extraction of a digital library to a structured database from a nanosciences
  graduate program. Preprint, 2026a (doi:[10.13140/RG.2.2.15334.59204](https://doi.org/10.13140/RG.2.2.15334.59204)).
- CARDOSO, L. B. *et al.* Automatic mapping of research lines on nanosciences literature with topic modeling, LLMs
  and the OpenAlex classifier. Preprint, 2026b (doi:[10.13140/RG.2.2.14836.59523](https://doi.org/10.13140/RG.2.2.14836.59523)).
- CHEN, J. *et al.* M3-Embedding. Findings of ACL, 2024 (doi:[10.18653/v1/2024.findings-acl.137](https://doi.org/10.18653/v1/2024.findings-acl.137)).
- COHEN, J. A coefficient of agreement for nominal scales. Educational and Psychological Measurement, 20(1), 1960
  (doi:[10.1177/001316446002000104](https://doi.org/10.1177/001316446002000104)).
- GROOTENDORST, M. BERTopic. arXiv, 2022 (doi:[10.48550/arXiv.2203.05794](https://doi.org/10.48550/arXiv.2203.05794)).
- LEE, D. D.; SEUNG, H. S. Learning the parts of objects by non-negative matrix factorization. Nature, 401, 1999
  (doi:[10.1038/44565](https://doi.org/10.1038/44565)).
- MCINNES, L.; HEALY, J.; MELVILLE, J. UMAP. arXiv, 2018 (doi:[10.48550/arXiv.1802.03426](https://doi.org/10.48550/arXiv.1802.03426)).
- OURRESEARCH. OpenAlex topic classification, v2.0.0, 2026. https://github.com/ourresearch/openalex-topic-classification
- OURRESEARCH. openalex-sdgs, v1.0.0, 2026. https://github.com/ourresearch/openalex-sdgs
- PRIEM, J.; PIWOWAR, H.; ORR, R. OpenAlex. arXiv, 2022 (doi:[10.48550/arXiv.2205.01833](https://doi.org/10.48550/arXiv.2205.01833)).
- ROBERTSON, S.; ZARAGOZA, H. The probabilistic relevance framework: BM25 and beyond, 2009
  (doi:[10.1561/1500000019](https://doi.org/10.1561/1500000019)).
- RÖDER, M.; BOTH, A.; HINNEBURG, A. Exploring the space of topic coherence measures. WSDM, 2015
  (doi:[10.1145/2684822.2685324](https://doi.org/10.1145/2684822.2685324)).
- SINGH, A. *et al.* SciRepEval. EMNLP, 2023 (doi:[10.18653/v1/2023.emnlp-main.338](https://doi.org/10.18653/v1/2023.emnlp-main.338)).
- VINH, N. X.; EPPS, J.; BAILEY, J. Information theoretic measures for clusterings comparison. JMLR, 11, 2010.
  https://www.jmlr.org/papers/v11/vinh10a.html
- WANG, L. *et al.* Multilingual E5 text embeddings: a technical report. arXiv, 2024
  (doi:[10.48550/arXiv.2402.05672](https://doi.org/10.48550/arXiv.2402.05672)).
