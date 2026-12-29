# The collection of biases

A bias here is a risk built into a design, a measurement or an analysis, in either direction: it can make a treatment look better or worse than it is. It says nothing about anyone's intentions. Most entries are the classics of epidemiology (Catalogue of Bias, RoB 2, ROBINS-I, target trial emulation); the entries on timing, dose, comparator, prior use, case-counting windows and healthy adherers owe much to the disputes over Covid-19 treatments and vaccines, where critics of every side described them in detail (sources at the end). Their methods are kept, not their verdicts.

59 entries. Usual direction: *over* the effect looks larger than it is, *under* smaller, *harms* harms look rarer, *either* depends on the study.

| Bias | Studies | Usual direction | Question asked | Counts as handled |
|---|---|---|---|---|
| **Healthy user or healthy vaccinee** | cohort, case-control, cross-sectional | over | Are people who took the treatment or vaccine healthier, richer or more careful than those who did not? Is the 'effect' already present in the first days, or on outcomes the treatment cannot influence (deaths from other causes)? | negative control outcome such as non-specific mortality reported; frailty or prior care use measured; caution in the conclusion |
| **Confounding by indication or severity** | cohort, case-control | either | Was the treatment given to sicker patients (it then looks harmful or useless) or withheld from the dying (it then looks protective)? Was severity at the start measured and adjusted for? | severity at baseline adjusted for; active comparator; discussion of who was chosen for treatment |
| **Unmeasured confounding** | cohort, case-control, cross-sectional | either | Which obvious common causes of exposure and outcome (smoking, income, frailty, access to care, earlier infection) are missing from the adjustment? Did adjustment change the estimate a lot, a sign that more may remain? | named missing confounders; E-value or sensitivity analysis |
| **Confounding by calendar time** | cohort, case-control, cross-sectional | either | Were groups treated at different periods, while care, testing, variants or background risk were changing? Is a before-after change blamed on the treatment alone? | groups matched or stratified on calendar time; concurrent controls; secular trend discussed |
| **Selection of participants** | randomised trial, cohort, case-control, cross-sectional, screening, prediction model | either | Did the way people entered, answered or were excluded depend on both exposure and outcome (volunteers, non-response, hospital or referred patients only, tested people only, people present in records because they are ill, many exclusions after the fact)? Can conditioning on such a common effect create an association by itself (collider, Berkson)? | flow of all eligible people with reasons; comparison of included and excluded |
| **Unequal testing or health-seeking** | cohort, case-control | either | Did one group get tested, coded or seen by a doctor more often than the other, so that more (or fewer) cases were found in it? In a test-negative design, does being tested depend on the exposure? | testing rates by group; symptoms required for testing; severe outcomes used |
| **Earlier infection or prior exposure in the comparison group** | randomised trial, cohort, case-control | under | Were people who were already immune, already recovered or already exposed counted among the participants or controls? If unknown, is it said? | prior infection measured, excluded or analysed apart |
| **Immortal time** | cohort, case-control | over | Between the start of follow-up and the moment the person counts as treated, could the outcome not occur, or was it credited to the untreated? Is treatment defined by something that happened later? | time zero aligned with eligibility and treatment start; time-varying exposure; landmark or cloning |
| **Early events not counted (case-counting window)** | randomised trial, cohort, case-control | over | Were events in the first days after the dose or first intake (for example 14 days) left out, or moved to the untreated or partly treated group, while the comparison group had no such window? Are the omitted events reported? | all events since first dose reported; same window applied to both groups |
| **Prevalent users and survivors** | cohort, case-control | either | Does the treated group consist of people who had already tolerated or survived the treatment for a while, those harmed early having stopped (depletion of susceptibles)? In a case-control or cross-sectional study, are only surviving or lasting cases seen (Neyman)? | new-user design; duration of earlier use reported |
| **Follow-up too short or stopped early** | randomised trial, cohort | either | Is follow-up long enough for the benefit to last and for delayed or rare harms to appear? Was the trial stopped early, or was the placebo group treated and the comparison lost? | limits of duration stated; stopping rule given; durability not claimed |
| **Treatment started too late** | randomised trial, cohort, systematic review | under | Given how the treatment is supposed to act, was it started within the useful window? What was the real delay from symptoms, delivery time included? Is a negative result extended to early use? | delay reported and analysed; conclusion limited to the stage studied |
| **Unsuitable dose, duration or way of taking it** | randomised trial, cohort, systematic review | either | Is the dose too low or the course too short to work, or so high that toxicity may hide a benefit? Was it taken as recommended (with food, for instance)? Are drug levels known? | dose justified; levels or dose-response shown; conclusion limited to this regimen |
| **Unsuitable comparator or active placebo** | randomised trial, cohort, systematic review | either | Is the comparison weaker than usual care or badly dosed (the new treatment looks better), or does the placebo itself act or cause side effects (benefit or harm is hidden)? Is the placebo's content stated? | comparator justified; composition of placebo given |
| **Treatment taken by the control group** | randomised trial, cohort | under | Could controls obtain the treatment or a close relative of it, before or during the study? Was recent use an exclusion, and was use measured? | prior and concurrent use recorded and reported by group |
| **Reverse causation (early symptoms change the exposure)** | cohort, case-control, cross-sectional | either | Could the disease, before it was diagnosed, have led people to start or stop the treatment or habit (protopathic bias, sick quitters)? Is exposure clearly earlier than the outcome? | lag period between exposure and outcome; exposure measured well before |
| **Cluster or crossover design not allowed for** | randomised trial | either | If groups of people were randomised, were participants recruited after allocation was known, and does the analysis allow for clusters? If each person received both treatments, can the first still act during the second? | recruitment before allocation; intraclass correlation; washout and period effect tested |
| **Selection before randomisation (run-in, enrichment)** | randomised trial | either | Were people who tolerated the drug badly, did not respond or did not comply removed before randomisation, so that harms look rarer or benefit larger than in practice? | numbers and reasons of people removed before randomisation |
| **Non-inferiority margin** | randomised trial | either | Is the accepted loss of effect justified clinically and fixed in advance? Do poor adherence or a weak comparator make two treatments look alike? | margin justified; both intention-to-treat and per-protocol shown |
| **Adherence and analysis population** | randomised trial, cohort | either | Were people who did not take the treatment left out or regrouped? Do the intention-to-treat and per-protocol results differ, and which one carries the conclusion? | intention-to-treat first; adherence reported |
| **Unequal other care** | randomised trial, cohort | either | Did the groups receive other treatments, visits or attention in different amounts? Could being watched change behaviour (Hawthorne)? | co-treatments compared by group |
| **Lack of blinding** | randomised trial, cohort | over | Did patients, carers or assessors know the group, with an outcome open to judgement? Could side effects have revealed it, and was the success of blinding checked? | objective outcome; blinded assessors; blinding tested |
| **Randomisation or concealment** | randomised trial | over | Is the method given, could the next allocation be foreseen, and are the groups unlike at the start in a way that matters? | central allocation; baseline table with imbalances discussed |
| **Soft, surrogate or insensitive endpoint** | randomised trial, cohort | either | Does the main outcome matter to patients, or is it a laboratory value, or a vague one such as 'all symptoms gone at day 21'? Could it miss a real effect, or show one without benefit? | choice of outcome justified; clinical outcomes also given |
| **Composite endpoint** | randomised trial, cohort, systematic review | over | Is a combined outcome driven by its mildest or most subjective part, while deaths do not change? | each component reported |
| **Misclassified exposure, outcome or cause of death** | randomised trial, cohort, case-control, cross-sectional, screening, prediction model | either | How sure are exposure and outcome, and how large is the measurement error (random error usually dilutes an association)? Can the cause of death or the diagnosis depend on the group (dying 'with' or 'of', unknown status counted as untreated)? Is all-cause mortality given? | validated codes; blinded adjudication; all-cause mortality reported |
| **Losses and missing data** | randomised trial, cohort, prediction model | either | How many were lost, are losses unequal between groups, and how do they compare with the number of events? | flow diagram; imputation and sensitivity analysis |
| **Recall and self-report** | case-control, cross-sectional | either | Do cases remember or report exposure differently from controls? | records used instead of memory; limits stated |
| **Harms poorly looked for** | randomised trial, cohort, systematic review | harms | Were harms actively sought, for long enough, and shown by group with serious events? Are they waved away as 'unrelated' or 'mild' without criteria? Is 'safe' claimed from a study too small to see rare events? | active collection; serious events by group; limits on rare events stated |
| **Relative effect without absolute risk** | randomised trial, cohort, systematic review | over | Is the benefit announced as a relative reduction only? Are the absolute difference and the number needed to treat given, and are benefits and harms put on the same scale? | absolute difference or number needed to treat in the abstract or discussion |
| **Too few events: 'no significant difference' read as 'no effect'** | randomised trial, cohort, systematic review | under | Were fewer events seen than planned? Does the confidence interval still contain a useful benefit or a serious harm while the conclusion says 'no effect' or 'no difference'? | interval discussed; conclusion says 'inconclusive' |
| **Population at too low a risk to show an effect** | randomised trial, cohort | under | Were young, healthy, already immune or already recovering people enrolled, so that there was little left to improve? | baseline risk stated; subgroup at risk analysed |
| **Many analyses, few announced** | randomised trial, cohort, case-control, cross-sectional | over | How many outcomes, subgroups, cut-offs, time points or models were tried? Is a subgroup or secondary result raised to the main message? | correction or plain statement that analyses are exploratory |
| **Outcomes or criteria changed on the way** | randomised trial, cohort, systematic review | either | Do the registered and published outcomes, sample size, inclusion delay or analysis differ? Is a change dated and justified, before or after the data were seen? | registration number; changes listed with dates |
| **Adjusting for a consequence of the treatment** | cohort, case-control | either | Does the model adjust for, or restrict to, something that happened after the treatment and may come from it? | causal diagram or justification of each covariate |
| **Competing risks and informative censoring** | cohort | either | Could death from another cause, a change of group or departure hide the outcome, unequally between groups? | competing-risk model; reasons for censoring |
| **One average figure for an effect that changes with time** | randomised trial, cohort, systematic review | either | Does one hazard ratio or one effectiveness figure hide an early harm, a waning benefit or crossing curves? | effect given by period; proportional hazards checked |
| **Same people or units counted several times** | randomised trial, cohort, case-control, cross-sectional, screening | over | Are several measures, eyes, teeth, visits or infections of one person treated as independent, which makes the interval too narrow? | mixed model, clustering of standard errors or one unit per person |
| **Unsure denominators** | cohort, cross-sectional | either | Are rates built on a count of people that is itself estimated or out of date (unvaccinated, untreated, uninfected people, residents)? Are deaths, moves or people of unknown status put in one group by default? | source of the population count; sensitivity to its error |
| **Choice of the reference period or expected figure** | cross-sectional | either | Would another reference period, trend or model of the expected number (excess deaths, interrupted series) change the result or its sign? Were the start and end dates chosen after seeing the data? | several baselines shown |
| **Regression to the mean** | cross-sectional | over | Were people chosen because a value was extreme, then found improved without a comparison group? | control group; repeated baseline |
| **Conclusions about people from data on groups** | cross-sectional | either | Is a link between countries or regions presented as an effect on individuals? | ecological fallacy named |
| **Lead time, length time and overdiagnosis** | screening | over | Is longer survival after diagnosis presented as benefit, when diagnosis was simply earlier or found cases that would never have mattered? | mortality in all invited people; overdiagnosis estimated |
| **Patients unlike real practice, or not all verified** | screening | over | Was the reference standard itself sound and independent of the test studied, and were unclear results left out? Was accuracy measured on clearly ill and clearly healthy people, or was the reference test done only on some, or read knowing the first result? | consecutive patients; same reference test for all, read blind |
| **Better tests that move patients between stages** | cohort, case-control, cross-sectional, screening | over | Did a new test or definition reclassify patients, so that every group seems to do better without anyone living longer? | same staging method in both groups or periods |
| **Cut-off chosen on the same data** | screening, prediction model | over | Was the threshold that gives the announced accuracy chosen after looking at these very data? | threshold fixed in advance or tested on other patients |
| **Model tested on what it has learned** | prediction model | over | Is performance measured on patients the model never saw, in another place or period? Too many variables for the number of events? Could an input reveal the answer (leakage)? Is calibration given, and performance by group of patients? | external validation; calibration; events per variable |
| **Benefit or harm put into the model, not observed** | prediction model, cross-sectional, systematic review | either | Are lives saved, cases avoided or harms caused computed from an effect that was assumed, sometimes taken from biased studies, and then presented as a finding? How far does the result move with the assumptions? | assumptions listed; wide sensitivity analysis; wording says 'estimated by the model' |
| **Choice of studies** | systematic review | either | Do the inclusion rules, set before or after seeing results, leave out studies pointing the other way (observational, combined treatments, preprints)? Are included studies outside the stated criteria? Are the same rules used as for comparable treatments? | registered protocol; list of excluded studies with reasons |
| **Mixing early and late treatment, doses or populations** | systematic review | under | Are studies of different stages, doses or outcomes pooled so that a real difference is averaged away, or split so that each part is too small to conclude? | analysis by stage and dose; heterogeneity explored |
| **One dominant study, or a model that hides doubt** | systematic review | either | Does one trial carry most of the weight, with its own flaws? Does a fixed-effect model give a narrow interval despite heterogeneity? Would the conclusion change without that study? | leave-one-out analysis; both models shown |
| **Uneven rating of study quality** | systematic review | either | Are 'low' and 'high risk of bias' justified study by study, by the same rules whatever the result, rather than by journal or format? Is evidence downgraded for imprecision although the interval is narrow? | judgement and reason for each study; two independent raters |
| **Unreliable, overlapping or duplicate studies included** | systematic review | either | Do included studies share patients, or have some been retracted or seriously questioned? What remains without them? | check for retraction and overlap; analysis without doubtful studies |
| **Indirect comparisons** | systematic review | either | Are treatments ranked although they were never compared directly, in studies whose patients or periods differ? | transitivity and consistency examined |
| **Unpublished or delayed results** | systematic review | over | Are registered but unpublished studies looked for? Are small studies all on one side? | registers searched; funnel plot or test |
| **Conclusion stronger than, or unlike, the results** | randomised trial, cohort, case-control, cross-sectional, screening, systematic review, prediction model | either | Does the abstract or title say more than the main result allows: cause from association, 'no benefit' from an uncertain result, a secondary result in place of the main one, other populations or stages included? | conclusion matches the main outcome and its uncertainty |
| **One-sided account of earlier work** | randomised trial, cohort, case-control, cross-sectional, screening, systematic review, prediction model | either | Judging only from the text, are results that point the other way mentioned and answered, or is only agreeing work cited and disagreement dismissed by authority, by label or by the journal it appeared in? | opposing evidence cited and discussed on its merits |
| **Funding and interests** | randomised trial, cohort, case-control, cross-sectional, screening, systematic review, prediction model | either | Who paid, who held the data and did the analysis, and what ties are declared, commercial, institutional or intellectual, for or against the treatment? Is the sponsor's role stated? A declared interest is a reason to read closely, not a flaw in itself. | role of the sponsor and ties stated; independent analysis |
| **Applying the result to other people** | randomised trial, cohort, case-control, cross-sectional, screening, systematic review, prediction model | either | Who was left out (old, frail, pregnant, ill people, one sex, some ethnic groups), and does the conclusion extend to them, to other places, or to other stages of the disease? | limits of the population stated |

## How it covers the literature

Nothing here is a judgement on a paper: it shows where each bias of the literature is asked about.

### Catalogue of Bias

| There | Here |
|---|---|
| adherence | Adherence and analysis population; Healthy user or healthy vaccinee |
| admission rate | Selection of participants |
| affiliation | Funding and interests |
| allocation | Randomisation or concealment |
| alls well literature | One-sided account of earlier work; Conclusion stronger than, or unlike, the results |
| apprehension | Misclassified exposure, outcome or cause of death; Lack of blinding |
| ascertainment | Unequal testing or health-seeking; Lack of blinding |
| attrition | Losses and missing data |
| availability | One-sided account of earlier work |
| biases of rhetoric | Conclusion stronger than, or unlike, the results; One-sided account of earlier work |
| centripetal | Selection of participants |
| channelling | Confounding by indication or severity |
| chronological | Confounding by calendar time |
| citation | One-sided account of earlier work |
| collider | Selection of participants; Adjusting for a consequence of the treatment |
| compliance | Adherence and analysis population |
| confirmation | One-sided account of earlier work; Lack of blinding |
| confounding | Unmeasured confounding; Confounding by indication or severity; Healthy user or healthy vaccinee |
| confounding by indication | Confounding by indication or severity |
| data dredging | Many analyses, few announced |
| detection | Unequal testing or health-seeking; Lack of blinding |
| diagnostic access | Unequal testing or health-seeking; Selection of participants |
| diagnostic suspicion | Unequal testing or health-seeking; Lack of blinding |
| differential reference | Patients unlike real practice, or not all verified |
| early stopping | Follow-up too short or stopped early |
| editor | not visible in one paper |
| eminence | One-sided account of earlier work |
| end digit preference | Misclassified exposure, outcome or cause of death |
| hawthorne effect | Unequal other care |
| healthy user | Healthy user or healthy vaccinee |
| hot stuff | not visible in one paper |
| hypothetical | Soft, surrogate or insensitive endpoint |
| immortal time | Immortal time |
| incorporation | Patients unlike real practice, or not all verified |
| industry sponsorship | Funding and interests |
| information | Misclassified exposure, outcome or cause of death |
| informed presence | Selection of participants; Unequal testing or health-seeking |
| insensitive measure | Soft, surrogate or insensitive endpoint |
| lack of blinding | Lack of blinding |
| language | Choice of studies |
| lead time | Lead time, length time and overdiagnosis |
| length time | Lead time, length time and overdiagnosis |
| mimicry | Misclassified exposure, outcome or cause of death |
| misclassification | Misclassified exposure, outcome or cause of death |
| nepotism | not visible in one paper |
| non contemporaneous control | Confounding by calendar time |
| non response | Selection of participants |
| novelty | Conclusion stronger than, or unlike, the results |
| observer | Lack of blinding |
| one sided reference | One-sided account of earlier work |
| outcome reporting | Outcomes or criteria changed on the way; Many analyses, few announced |
| partial reference | Patients unlike real practice, or not all verified |
| perception | Lack of blinding; Misclassified exposure, outcome or cause of death |
| performance | Lack of blinding; Unequal other care |
| popularity | Unequal testing or health-seeking; Selection of participants |
| positive results | Unpublished or delayed results |
| prestige | One-sided account of earlier work; Uneven rating of study quality |
| prevalence incidence neyman | Prevalent users and survivors |
| previous opinion | Lack of blinding |
| publication | Unpublished or delayed results |
| racial | Applying the result to other people |
| recall | Recall and self-report |
| referral filter | Selection of participants |
| regression dilution | Misclassified exposure, outcome or cause of death |
| repeated peaks | Many analyses, few announced |
| reporting biases | Outcomes or criteria changed on the way; Unpublished or delayed results |
| review biases | Choice of studies; Uneven rating of study quality |
| sampling | Selection of participants; Applying the result to other people |
| selection | Selection of participants |
| sick quitter | Reverse causation (early symptoms change the exposure) |
| spectrum | Patients unlike real practice, or not all verified |
| spin | Conclusion stronger than, or unlike, the results |
| stage migration | Better tests that move patients between stages |
| starting time | Immortal time |
| sticky diagnosis | Misclassified exposure, outcome or cause of death |
| substitution game | Soft, surrogate or insensitive endpoint |
| unacceptability | Misclassified exposure, outcome or cause of death; Losses and missing data |
| unacceptable disease | Misclassified exposure, outcome or cause of death |
| unmasking detection signal | Unequal testing or health-seeking |
| verification | Patients unlike real practice, or not all verified |
| volunteer | Selection of participants; Healthy user or healthy vaccinee |
| white hat | Conclusion stronger than, or unlike, the results; One-sided account of earlier work |
| wrong sample size | Too few events: 'no significant difference' read as 'no effect' |

### RoB 2 (randomised trials)

| There | Here |
|---|---|
| randomisation process | Randomisation or concealment |
| deviations from intended interventions | Adherence and analysis population; Treatment taken by the control group; Unequal other care; Lack of blinding |
| missing outcome data | Losses and missing data |
| measurement of the outcome | Lack of blinding; Misclassified exposure, outcome or cause of death; Soft, surrogate or insensitive endpoint |
| selection of the reported result | Outcomes or criteria changed on the way; Many analyses, few announced |
| cluster and crossover variants | Cluster or crossover design not allowed for |

### ROBINS-I (non-randomised studies)

| There | Here |
|---|---|
| confounding | Healthy user or healthy vaccinee; Confounding by indication or severity; Unmeasured confounding; Confounding by calendar time |
| classification of interventions | Misclassified exposure, outcome or cause of death; Immortal time |
| selection of participants | Selection of participants; Prevalent users and survivors; Immortal time; Early events not counted (case-counting window) |
| deviations | Adherence and analysis population; Treatment taken by the control group; Unequal other care |
| missing data | Losses and missing data |
| measurement of outcomes | Misclassified exposure, outcome or cause of death; Unequal testing or health-seeking; Lack of blinding |
| reported result | Outcomes or criteria changed on the way; Many analyses, few announced |

### QUADAS-2 (diagnosis)

| There | Here |
|---|---|
| patient selection | Patients unlike real practice, or not all verified; Selection of participants |
| index test | Cut-off chosen on the same data; Patients unlike real practice, or not all verified |
| reference standard | Patients unlike real practice, or not all verified |
| flow and timing | Patients unlike real practice, or not all verified; Losses and missing data |

### ROBIS and AMSTAR 2 (reviews)

| There | Here |
|---|---|
| eligibility and protocol | Choice of studies; Outcomes or criteria changed on the way |
| identification and selection | Choice of studies; Unpublished or delayed results |
| appraisal of studies | Uneven rating of study quality; Unreliable, overlapping or duplicate studies included |
| synthesis | Mixing early and late treatment, doses or populations; One dominant study, or a model that hides doubt; Indirect comparisons |
| funding of included studies | Funding and interests |
| conclusions | Conclusion stronger than, or unlike, the results |

### PROBAST (prediction models)

| There | Here |
|---|---|
| participants and predictors | Selection of participants; Model tested on what it has learned |
| outcome | Misclassified exposure, outcome or cause of death |
| analysis | Model tested on what it has learned; Cut-off chosen on the same data |

### Pharmacoepidemiology (reviews, ENCePP guide)

| There | Here |
|---|---|
| protopathic | Reverse causation (early symptoms change the exposure) |
| depletion of susceptibles | Prevalent users and survivors |
| immortal time | Immortal time |
| informative censoring | Competing risks and informative censoring |
| surveillance | Unequal testing or health-seeking |
| time-varying confounding | Adjusting for a consequence of the treatment; Unmeasured confounding |
| healthy vaccinee | Healthy user or healthy vaccinee |
| case-counting window | Early events not counted (case-counting window) |
| test-negative design | Unequal testing or health-seeking; Selection of participants |

### Other classics of epidemiology and trial method

| There | Here |
|---|---|
| harms under-reported (CONSORT Harms) | Harms poorly looked for |
| composite endpoints | Composite endpoint |
| run-in and enrichment | Selection before randomisation (run-in, enrichment) |
| non-inferiority | Non-inferiority margin |
| non-proportional hazards, waning | One average figure for an effect that changes with time |
| unit of analysis | Same people or units counted several times |
| numerator-denominator mismatch | Unsure denominators |
| choice of baseline for excess mortality | Choice of the reference period or expected figure |
| regression to the mean | Regression to the mean |
| ecological fallacy, Simpson's paradox | Conclusions about people from data on groups |
| circular modelling | Benefit or harm put into the model, not observed |

### Raised by critics of Covid-19 studies

| There | Here |
|---|---|
| late treatment | Treatment started too late |
| dose, duration, taken fasting | Unsuitable dose, duration or way of taking it |
| low-risk participants | Population at too low a risk to show an effect |
| earlier users of the drug included | Treatment taken by the control group |
| active placebo | Unsuitable comparator or active placebo |
| vague endpoint | Soft, surrogate or insensitive endpoint |
| expected events overestimated | Too few events: 'no significant difference' read as 'no effect' |
| delivery delay ignored | Treatment started too late |
| recovered patients included | Population at too low a risk to show an effect; Earlier infection or prior exposure in the comparison group |
| criteria changed on the way | Outcomes or criteria changed on the way |
| results published late | Unpublished or delayed results |
| studies chosen or rated unevenly | Choice of studies; Uneven rating of study quality |
| stages pooled or split | Mixing early and late treatment, doses or populations |
| conclusion unlike the data | Conclusion stronger than, or unlike, the results |
| population already immune | Earlier infection or prior exposure in the comparison group |
| early events after the dose left out | Early events not counted (case-counting window) |
| cause of death | Misclassified exposure, outcome or cause of death |
| relative risk only | Relative effect without absolute risk |

## Sources

- Catalogue of Bias, University of Oxford: https://catalogofbias.org
- Sterne et al. RoB 2, BMJ 2019;366:l4898, and ROBINS-I, BMJ 2016;355:i4919
- QUADAS-2, ROBIS, AMSTAR 2 and PROBAST for diagnosis, reviews and prediction models
- Hernán and Robins. Using big data to emulate a target trial, Am J Epidemiol 2016;183:758
- Shahar. Effectiveness of a Covid mRNA vaccine against two early variants, Cureus 2025 (PMC12449847): healthy vaccinee and case-counting window
- c19early.org, discussion sections: delay, dose, confounding, interests. An advocacy site for some of the treatments it reviews
- F. Stalder, thread of 1 January 2023: a polemical list of design choices that hide a benefit
