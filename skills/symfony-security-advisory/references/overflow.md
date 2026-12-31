# Overflow (continued from SKILL.md)

- **Summary**: the title of the record.
- **Description**: `### Description`, `### Resolution` and `### Credits`
  sections. The first two become the description of the record. The Credits
  section stays out of it, since descriptions MUST NOT credit anyone (5.2.4).
  End the Resolution with the patch links, as in "The patches for this issue
  are available [here](https://github.com/OWNER/REPO/commit/...)". They
  become the patch references of the record. A commit of the fix PR keeps its
  hash when it's merged in the public repository, so you can write the link
  before the release.
- **Affected products**: one entry per affected package and maintained branch,
  with the vulnerable range and the patched version. A component of the
  symfony/symfony monorepo also needs entries for `symfony/symfony`, which
  contains it. Write ranges like `>=6.1, <6.4.39`. Give a precise lower bound
  only when a known version introduced the flaw. Otherwise use the major
  version, like `>=7, <7.4.13`, and no lower bound on the oldest branch. A
  branch that gets no more releases has no patched version of its own. The
  range of the next branch covers it, like `>=8, <8.1.7`.
- **CWE**: required (5.1.7). Prefer the most specific weakness, and add the
  impact class when it helps, like CWE-184 with CWE-918.
- **CVSS**: a 4.0 vector. An advisory has a single vector, and setting one
  with `cvss_vector_string` replaces the other version. Explain the value of
  each metric in the private issue, so that reviewers can check it. Compute
  the score before you propose a vector. In 4.0, `AT:P` lowers a score less
  than people expect.
- **Credits**: GitHub accounts with their role (finder, reporter, remediation
  developer...). Ask people how they want to be credited. Those without a
  GitHub account are credited with an overlay, see step 4. List each account
  once, since the API answers with an empty 500 error when a login appears
  twice.

## 3. Reserve the CVE ID

Reserve the ID with cvelib once the draft is complete, for the year of the
reservation or of the disclosure (4.2.19):

```bash
cve reserve                     # one ID; add a count for several
gh api -X PATCH repos/OWNER/REPO/security-advisories/GHSA-xxxx-xxxx-xxxx -f cve_id=CVE-YYYY-NNNNN
```

Never use the "Request CVE ID" button of GitHub: GitHub would assign its own
ID. An ID that ends up unused MUST be rejected (4.5.3.5), for example when two
reports turn out to be the same flaw:
`cve reject CVE-YYYY-NNNNN -j '{"rejectedReasons": [{"lang": "en", "value": "..."}]}'`.

Then the ID goes everywhere the vulnerability is tracked, for example:

- to the reporter (4.3.3);
- on the fix PRs, with the `Has CVE` label;
- at the start of the title of the blog post, followed by the summary of the
  advisory, so that https://symfony.com/cve-2026-12345 finds the post;
- in the entry for FriendsOfPHP/security-advisories, prepared in private until
  the release. The script below writes a `CVE-YYYY-NNNNN.yaml` file for each Composer package
  of the advisory, `symfony/symfony` included. Until the tags exist, the
  branches that get a fix have `time: ~`, so run the script again on the day
  of the release. Then run `php validator.php` in the checkout.

```bash
php <skill>/scripts/ghsa-to-fop.php GHSA-xxxx-xxxx-xxxx [...] --repo=OWNER/REPO --output=path/to/security-advisories
```

The blog post is written from the advisory too, with a script of the private
repository of the team. A member of the team checks the drafts. Then the posts
are published right after the advisories.

## 4. Publish the CVE Record

Publish the advisory and the blog post first, since the record MUST NOT be
the first public disclosure (5.3.1). Then publish the record within 24 hours,
and no later than 72 hours (4.5.1.3, 4.5.1.4):

```bash
php <skill>/scripts/ghsa-to-cve.php GHSA-xxxx-xxxx-xxxx --cna-only --output=cna.json
cve publish CVE-YYYY-NNNNN -f cna.json
cve show CVE-YYYY-NNNNN -c       # check the published record
```

The script uses the organization ID of our CNA. The test instance has another
one, so set `CVE_ORG_ID` there, to what `cve org --raw | jq -r .UUID` prints.

The script reads the advisory with `gh api`, from symfony/symfony unless
`--repo=OWNER/REPO` says otherwise. It maps the fields of the advisory to the
record, and adds a link to the https://symfony.com/cve-YYYY-NNNNN page. Then it
validates the result against the CVE JSON 5.1.1 schema, with opis/json-schema
that Composer installs on first use. An overlay adds what the advisory can't
hold, for example credits for people without a GitHub account, or tags:

```json
{"cna": {
    "credits": [{"lang": "en", "value": "Jane Doe", "type": "finder"}],
    "tags": ["unsupported-when-assigned"]
}}
```

Pass it with `--overlay=file.json`. Objects are merged and lists are replaced,
so a list in the overlay must be complete. Read the generated record before
publishing it, especially the description, the affected versions and the
credits. The script warns when the Credits section thanks someone that the
record doesn't credit, like a reporter without a GitHub account. When a GitHub
account has no name, the record credits its login, so give the person's name
with an overlay.

## 5. Keep the record up to date

When something material changes, like a fixed version, a new reference or a
corrected range, update the advisory (4.5.3.1). Then regenerate the record and
publish it again, since `cve publish` updates a published record. The
advisory and the record MUST NOT contradict each other (4.5.2.3).

When a published ID turns out to be wrong, like a duplicate or a flaw that
isn't one, reject it with an explanation (4.5.3.6, 4.5.3.7).

## 6. Answer CVE requests and disputes

People write to security@symfony.com to request a CVE ID or to dispute one of
our decisions. Open a private issue for each message. Our public policy at
https://symfony.com/cna commits us to these delays:

- we answer within 72 hours when someone requests a CVE ID for a vulnerability
  that is already public;
- we acknowledge a dispute within 3 business days, and we decide within 5
  more, or we say that we need more time (4.6);
- the person can escalate to Red Hat when we need more than 15 business days,
  or when they disagree with our decision.

While a dispute that looks legitimate is open, the record gets the `disputed`
tag, with an overlay.
