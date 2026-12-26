---
title: "Privacy principles"
description: "The principles behind using health data without harming the people in it: identifiers and quasi-identifiers, purpose and consent, minimisation, and governance with the Five Safes; then GDPR, HIPAA, and how countries without comprehensive laws handle health data. Not legal advice."
sidebar:
  order: 8
  label: "8. Privacy principles"
---

Health data is among the most sensitive data there is. A diagnosis of HIV, a mental health condition, a pregnancy, a missed vaccination in a community that distrusts vaccines: released carelessly, any of these can lead to stigma, discrimination or worse. And unlike a password, a diagnosis cannot be changed after it leaks.

Analytics creates particular risks, because it gathers many people's records in one place and then releases things derived from them. This part covers the principles; [Part 9](../de-identification/) the techniques for records; [Part 10](../releasing-aggregates/) the techniques for published tables.

**This part is not legal advice.** It describes the main frameworks so you can find your way around them and ask good questions. What applies to your data depends on your country, your organisation and your purpose: ask your data protection officer, your ethics committee or a lawyer.

## Identifiers, quasi-identifiers and sensitive attributes

The fields in a health record carry different kinds of risk:

- **Direct identifiers** point to one person on their own: name, national identity number, medical record number, telephone number, email address, exact home address, a photograph.
- **Quasi-identifiers** do not identify anyone alone, but combinations do: date of birth, sex, postcode or village, ethnicity, occupation, dates of admission or vaccination, rare conditions.
- **Sensitive attributes** are what you would not want linked to a person: diagnoses, test results, treatments.

Removing the direct identifiers is the obvious step, and not nearly enough. In a well-known study of the 1990 US census, Latanya Sweeney estimated that 87% of the US population (216 million of 248 million) was likely unique on just three quasi-identifiers: five-digit ZIP code, sex and full date of birth. A later analysis of the 2000 census put it at 63%, still a majority. Sweeney also showed it in practice, in Massachusetts in the 1990s: health insurance records of state employees, released by the state without names, linked to a public voter list by those same three fields, identified the record of the state's governor.

The synthetic children show the same thing at small scale. Among the 570 children in November's MCV1 cohort, 505 (89%) are the only one with their combination of sex, birth date and district ([Part 9](../de-identification/#date-shifting)).

So: any record-level data that contains quasi-identifiers is potentially identifiable, whatever has been removed. Treat it as personal data unless you have measured and reduced the risk.

## Purpose and consent

**Purpose limitation** is the principle that data collected for one purpose should not be used for an incompatible one without a proper basis. Health records are collected to care for patients; using them for public health monitoring, programme management or research is **secondary use**. Most legal frameworks allow secondary use for such purposes, under conditions, but the purpose must be stated in advance and respected.

**Consent** is one basis for using health data, not the only one, and often not the main one for analytics. Public health surveillance and routine programme monitoring usually rest on a public health mandate in law. Research usually needs approval from an **ethics committee** (an institutional review board), which may require consent, or may waive it when consent is impracticable and the risk is low. Know which basis your use rests on, and what conditions come with it.

A useful habit: write the purpose of each pipeline and each output in one sentence, and check every column and every release against it.

## Minimisation

**Data minimisation** means using only the data the purpose needs: the fewest people, the fewest fields, the coarsest detail, for the shortest time. It is the cheapest privacy protection there is, because data you never extracted cannot leak.

The capstone's views ([Part 3](../sql-on-fhir/)) apply it at the first step. Synthea's `Patient` records hold names, telephone numbers, street addresses, social security numbers and mothers' maiden names; the patient view takes none of them. It takes sex, birth date, death date, city, state and postal code. And even that is more than needed: no model uses the postal code, so a minimisation review would remove it from the view. Small things like this accumulate.

Minimisation applies at every layer:

- **Extract** only the resource types and fields the indicators need.
- **Keep** raw data only as long as you need to rebuild; set a retention period and delete when it passes. The raw layer holds the most identifying copy of all, so restrict it to the pipeline and encrypt it ([Part 2](../from-records-to-tables/#extract-load-transform)).
- **Release** aggregates rather than records whenever the question allows; release records generalised as far as the analysis allows ([Part 9](../de-identification/)).

## Governance

Technical controls work only inside a framework of decisions about who may do what, with which data, and who checks. That framework is **governance**. Two other guides cover it for their own field: the HIE guide for an [exchange between facilities](../../hie/in-production/#governance), and the CDS Hooks guide for [rules that reach clinicians](../../cds-hooks/designing-safe-cards/#governance). Its usual parts, for analysis:

- **Roles.** Who is responsible for the data (in GDPR terms, the *controller*), who processes it on their behalf (*processors*), and who looks after it day to day (*data stewards*). A data protection officer advises and checks.
- **Agreements.** A **data sharing agreement** between the organisation that holds the data and the one that receives it: the purpose, the fields, the security required, onward sharing (usually forbidden), publication rules, retention and deletion, and what happens on a breach.
- **Assessments.** A **data protection impact assessment** (DPIA) before a new use of sensitive data: what could go wrong, for whom, and how the risks are reduced.
- **Approvals.** Ethics review for research; programme or ministry approval for routine uses.
- **Access control.** Least privilege: each person gets only the access their role needs. Separate the people who hold the pseudonymisation key from the people who analyse the data ([Part 9](../de-identification/#keyed-hashes-pseudonyms-that-cannot-be-rebuilt)).
- **Audit.** Logs of who accessed what, reviewed. The [FHIR guide](../../fhir/security/#audit-provenance-and-consent-in-fhir) shows how FHIR records audit events and consent.
- **Incident response.** A plan, before you need it, for a breach: who to tell, how fast, what to do.

### The Five Safes

The **Five Safes**, developed at the UK Office for National Statistics and now used by many trusted research environments, is a compact way to think about governed access. Each “safe” is a question:

| Safe | Question |
|---|---|
| **Safe projects** | Is this use of the data appropriate, lawful and in the public interest? |
| **Safe people** | Can the users be trusted, and are they trained, to use it appropriately? |
| **Safe settings** | Does the environment where the data is used prevent unauthorised use? |
| **Safe data** | Has the data itself been treated to reduce the risk of identification? |
| **Safe outputs** | Are the results that leave the environment non-disclosive? |

The dimensions trade off against each other. Data that never leaves a secure environment, used by trained and approved people, can be more detailed; data released to the public must be safe on its own. Parts [9](../de-identification/) and [10](../releasing-aggregates/) are about *safe data* and *safe outputs*; the rest is governance.

## The main legal frameworks

### GDPR (European Union)

The **General Data Protection Regulation** applies to organisations established in the EU when they process personal data, wherever the people are, and to organisations elsewhere that offer goods or services to people in the EU or monitor them there. Points that matter most for health analytics:

- **Personal data** is any information relating to an identified or identifiable person, taking into account the means reasonably likely to be used to identify them.
- **Health data is a special category** (Article 9). Processing it is prohibited unless one of a list of conditions applies, which include explicit consent, public health, health care, and scientific research with safeguards.
- **Pseudonymisation** is processing so that the data can no longer be attributed to a person without additional information (such as a key) kept separately and protected. GDPR treats it as a safeguard, and pseudonymised data is generally still personal data. In September 2025, in *EDPS v SRB* (case C-413/23 P), the Court of Justice held that pseudonymised data is not automatically personal data for every party: for a recipient without the means reasonably likely to re-identify people, it may not be. The European Data Protection Board is revising its guidance in light of the judgment. For the organisation that holds the key, it remains personal data.
- **Anonymous data**, which no longer relates to an identifiable person by any means reasonably likely to be used, is outside the regulation. The bar is high, and it is a judgement about risk, not a property of a technique ([Part 9](../de-identification/)).
- **Principles** run through it: lawfulness, purpose limitation, minimisation, accuracy, storage limitation, integrity and confidentiality, and accountability (being able to show you complied).

### The European Health Data Space

The **European Health Data Space** regulation (EHDS, Regulation (EU) 2025/327) is now the main EU law on exactly this guide's subject, the secondary use of health data. It entered into force on 26 March 2025, and its secondary-use rules apply from March 2029 for most data, such as data from electronic health records, and from March 2031 for the rest, such as genomic data. Its rules map closely onto the Five Safes above:

- **Permits**: secondary use is allowed only for purposes the regulation lists, with a permit from a national **health data access body**; decisions to an individual's detriment and marketing are forbidden.
- **Secure processing environments**: the analysis happens inside one, and personal data cannot be downloaded from it.
- **Anonymised first**: pseudonymised data may be used only where anonymised data is not enough for the purpose.
- **No re-identification**: re-identifying people, or trying to, is forbidden.
- **Opt-out**: people can opt out of secondary use, simply and reversibly, with exceptions for some important public interest purposes.

### The United Kingdom

The UK has its own version of GDPR, the **UK GDPR**, alongside the Data Protection Act 2018, amended by the Data (Use and Access) Act 2025. The principles in this part apply in the same way; the Information Commissioner's Office publishes the guidance, including on anonymisation and pseudonymisation.

### Children's data

The capstone's lead example is a cohort of children. GDPR and most laws modelled on it give children's data extra protection: children may be less aware of the risks, and the data follows them for life. For public health analytics the lawful basis is usually a public task or public health, not consent, so the protections show up elsewhere: tighter minimisation, coarser release (a child's birth month and district identify more than an adult's), and particular care with anything that could reach a school or a family. Check what your law says about children, including the age at which a child decides for themselves.

### HIPAA (United States)

The **HIPAA Privacy Rule** applies to *covered entities* (health plans, health care clearinghouses, and providers who transmit health information electronically) and their *business associates*. It protects **protected health information** (PHI). Information that has been de-identified under the rule is no longer PHI. There are two methods:

- **Safe Harbor**: remove 18 kinds of identifier, including names, geographic units smaller than a state (the first three digits of a ZIP code may stay if the area they cover has more than 20,000 people), all elements of dates except the year, ages over 89, telephone numbers, medical record numbers and any other unique identifying number; and have no actual knowledge that what remains could identify someone.
- **Expert Determination**: a person with appropriate statistical knowledge determines, and documents, that the risk of identification is very small.

A **limited data set**, which keeps some dates and geography, may be shared for research, public health or health care operations under a data use agreement. HHS's de-identification guidance explains both methods in detail, and is useful reading wherever you work: the Safe Harbor list is a concrete checklist of what identifies people.

### Other countries

Most countries now have a data protection law: Graham Greenleaf counted 172 by March 2025, and UNCTAD's tracker lists 137 of 194 countries (71%) with legislation, and 48% of least developed countries. Most of these laws follow GDPR's pattern, treat health data as a special or sensitive category, and set up a regulator. A few that readers of this guide may work under, named to show where to look, not as a summary of each:

| Country | Law | Regulator |
|---|---|---|
| India | Digital Personal Data Protection Act 2023, with rules notified on 14 November 2025 and an eighteen-month period for phased compliance | Data Protection Board of India |
| Bangladesh | Personal Data Protection Act 2026 (Act No. 63 of 2026, 10 April 2026), which repealed the Personal Data Protection Ordinance 2025 and the Personal Data Protection (Amendment) Ordinance 2026; health data is sensitive personal data | National Data Management Authority, set up under the National Data Management Act 2026 |
| Kenya | Data Protection Act 2019; health data is sensitive personal data | Office of the Data Protection Commissioner |
| Nigeria | Nigeria Data Protection Act 2023 | Nigeria Data Protection Commission |
| South Africa | Protection of Personal Information Act (POPIA) | Information Regulator |
| Brazil | Lei Geral de Proteção de Dados (LGPD) | Agência Nacional de Proteção de Dados (ANPD), formerly the Autoridade Nacional de Proteção de Dados |

Read the current text and the regulator's guidance before you rely on any of them: several are new, and their rules are still being written.

**Moving data across borders** is where these laws most often stop a project. GDPR allows transfers out of the EU only to countries with an adequacy decision or under safeguards such as standard contractual clauses (Chapter V), and many national laws restrict transfers of health data or require it to stay in the country. Whether a ministry's data may sit in a foreign cloud, or be sent to an overseas research partner, is a legal question to settle before the architecture. **Federated analysis**, in which the code travels to the data and only aggregate results come back, as in OHDSI's network studies ([Part 5](../research-data-models/)), avoids the transfer altogether.

Some laws have no functioning regulator yet, and where there is no comprehensive law, or it is new, health data is still governed, by a patchwork:

- **Health sector laws and professional rules**: medical confidentiality in health laws, codes of conduct of medical councils, public health acts that mandate reporting and limit use.
- **Research ethics review**: national and institutional ethics committees, guided internationally by the CIOMS *International Ethical Guidelines for Health-related Research Involving Humans* (2016), whose Guideline 12 covers collecting, storing and using data in health-related research.
- **National policies and standards**: health information system policies, data sharing frameworks, and digital health strategies that set rules for access and publication.
- **Regional and international instruments**: the African Union's Malabo Convention on cyber security and personal data protection entered into force on 8 June 2023 for the countries that ratified it; the Council of Europe's Convention 108 (1981) has parties outside Europe, and for its modernised version, Convention 108+, the Council of Europe counted in May 2026 34 of the 38 ratifications it needs to enter into force; the OECD's Recommendation on Health Data Governance, adopted in December 2016, sets out principles for national health data governance frameworks.
- **Funders' and partners' requirements**: international programmes often require data protection terms in their agreements.

In practice, teams in such settings often adopt the principles of a mature framework (GDPR's or HIPAA's) as their own standard, through data sharing agreements and ethics approvals, even where the law does not require it. It is a sensible default: the principles are good ones, and data crosses borders more than people expect.

## A checklist for any new pipeline

Before the first real record flows:

1. **Purpose**: written in one sentence, and approved by whoever must approve it.
2. **Legal basis and approvals**: which law or mandate, which ethics approval or agreement, with what conditions.
3. **Minimisation**: the list of fields, each justified by the purpose.
4. **Setting**: where the data lives, who can access each layer, and how access is logged.
5. **Pseudonymisation**: which identifiers are replaced, where the key lives, and who can use it.
6. **Outputs**: what leaves, at what level of aggregation, with which disclosure controls ([Part 10](../releasing-aggregates/)).
7. **Retention**: how long each layer is kept, and how it is deleted.
8. **Incidents**: what happens if something goes wrong, and who decides.

## Things to try

1. The patient view has a `postal_code` column. Count the distinct postal codes, and how many of them have fewer than five people:

   ```python
   import duckdb
   print(duckdb.sql("""
       SELECT count(*) AS postal_codes, count(*) FILTER (WHERE n < 5) AS under_5,
              count(*) FILTER (WHERE n = 1) AS one_person
       FROM (SELECT postal_code, count(*) AS n FROM read_parquet('data/views/patient.parquet')
             GROUP BY postal_code)"""))
   ```

   <details><summary>What you should see</summary>

   315 postal codes, 79 with fewer than five people, and 15 with exactly one. For those 15 people, the postal code alone points to one record. A postal code is a quasi-identifier: harmless-looking, and identifying in combination or when areas are small. That is why the capstone's extracts never carry it.

   </details>

2. Sort the columns of the capstone's patient view (`patient_id`, `gender`, `birth_date`, `deceased_at`, `city`, `state`, `postal_code`) into identifiers, quasi-identifiers and sensitive attributes.

   <details><summary>What you should see</summary>

   `patient_id` is an identifier: it points to one record in the source system. `gender`, `birth_date`, `city`, `state` and `postal_code` are quasi-identifiers. `deceased_at` is both a quasi-identifier (deaths are rare and often public) and sensitive. The diagnoses and vaccinations in the other views are the sensitive attributes.

   </details>

## Sources

- European Commission, *European Health Data Space Regulation (EHDS)*: entry into force, secondary-use dates and safeguards ([health.ec.europa.eu](https://health.ec.europa.eu/ehealth-digital-health-and-care/european-health-data-space-regulation-ehds_en)), read 24 December 2026.
- Bangladesh's Personal Data Protection Act 2026, Act No. 63 of 2026: sections 2(4) (the Authority), 2(21) and 2(22) (sensitive and health data) and 44 (repeal of the Personal Data Protection Ordinance 2025, Ordinance No. 61 of 2025, and the Personal Data Protection (Amendment) Ordinance 2026, Ordinance No. 23 of 2026), Legislative and Parliamentary Affairs Division ([bdlaws.minlaw.gov.bd](https://bdlaws.minlaw.gov.bd/act-details-1692.html)), read 26 December 2026.
- India's DPDP Rules 2025: Press Information Bureau, *DPDP Rules, 2025 Notified*, 17 November 2025 ([pib.gov.in](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc20251117695301.pdf)), read 25 December 2026. The UK's laws and the other laws in the table are linked under [Laws and cases](../sources/#laws-and-cases) on the sources page, read 26 December 2026: Kenya's Data Protection Act 2019 (section 2, sensitive personal data, which includes health status; section 5, the Office of the Data Protection Commissioner), Nigeria's Act (listed by the Nigeria Data Protection Commission), South Africa's POPIA (which provides for the Information Regulator) and Brazil's LGPD (Article 55-A, in the wording of Lei nº 15.352 of 2026: the Agência Nacional de Proteção de Dados). Information Commissioner's Office, *Anonymisation* ([ico.org.uk](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-sharing/anonymisation/)), read 26 December 2026.
- Sweeney L. *Simple Demographics Often Identify People Uniquely*. Carnegie Mellon University, Data Privacy Working Paper 3, 2000 ([dataprivacylab.org](https://dataprivacylab.org/projects/identifiability/paper1.pdf)); Golle P. Revisiting the uniqueness of simple demographics in the US population. WPES 2006 ([crypto.stanford.edu](https://crypto.stanford.edu/~pgolle/papers/census.html)).
- Regulation (EU) 2016/679 (General Data Protection Regulation), Articles 4, 5, 9 and 89 and Recital 26 ([eur-lex.europa.eu](https://eur-lex.europa.eu/eli/reg/2016/679/oj)).
- Court of Justice of the European Union, judgment of 4 September 2025, *EDPS v SRB*, C-413/23 P, ECLI:EU:C:2025:645 ([curia.europa.eu](https://curia.europa.eu/juris/documents.jsf?num=C-413/23%20P)); European Data Protection Board, *Stakeholder event on anonymisation and pseudonymisation in light of the EDPS v SRB judgment: discussion paper*, 12 December 2025 ([edpb.europa.eu](https://www.edpb.europa.eu/system/files/2025-12/stakeholder-event-20251212-discussion-paper_en.pdf)).
- US Department of Health and Human Services, Office for Civil Rights, *Guidance Regarding Methods for De-identification of Protected Health Information in Accordance with the HIPAA Privacy Rule* ([hhs.gov](https://www.hhs.gov/hipaa/for-professionals/special-topics/de-identification/index.html)); 45 CFR 164.514.
- Greenleaf G. 172 countries with data privacy laws – year by year 1973–2025. *Privacy Laws & Business International Report* 195, 5 June 2025, 16–17 ([researchers.mq.edu.au](https://researchers.mq.edu.au/en/publications/172-countries-with-data-privacy-laws-year-by-year-1973-2025/)); UNCTAD, *Data protection and privacy legislation worldwide* ([unctad.org](https://unctad.org/page/data-protection-and-privacy-legislation-worldwide)).
- African Union, *Convention on Cyber Security and Personal Data Protection* (Malabo Convention), in force 8 June 2023, as stated in the African Union Commission's press release *AU holds a workshop on Cyber Diplomacy*, 16 April 2024 ([au.int](https://au.int/sites/default/files/pressreleases/43711-pr-Cyber_diplomacy_april_16_2024_REV.pdf)); Council of Europe, Convention 108 and the modernised Convention 108+ ([coe.int](https://www.coe.int/en/web/data-protection/convention108/modernised)), and *Republic of Moldova becomes the 34th State to ratify the Convention 108+*, 15 May 2026, for the 34 of 38 ratifications ([coe.int](https://www.coe.int/web/data-protection/-/republic-of-moldova-becomes-the-34th-state-to-ratify-the-convention-108-)), read 26 December 2026; OECD, *Recommendation of the Council on Health Data Governance*, OECD/LEGAL/0433 ([legalinstruments.oecd.org](https://legalinstruments.oecd.org/en/instruments/OECD-LEGAL-0433)); CIOMS in collaboration with WHO, *International Ethical Guidelines for Health-related Research Involving Humans*, fourth edition, 2016, Guideline 12 ([paho.org](https://www.paho.org/en/documents/international-ethical-guidelines-health-related-research-involving-humans)).
- Desai T, Ritchie F, Welpton R. *Five Safes: designing data access for research*. University of the West of England, Economics Working Paper 1601, 2016; Green E, Ritchie F. The present and future of the Five Safes framework. *Journal of Privacy and Confidentiality* 2023;13(2).
