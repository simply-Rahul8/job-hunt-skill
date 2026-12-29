# Apply playbook (learned 2026-11-19)

Applying always needs the user's explicit yes for that job in the current conversation. A request like "apply for all three" covers those three only.

## Answering application questions

Use `application_answers` in `checkpoint.json` for facts it already holds (name, email, phone, links, notice period, CTC, experience, relocation). Anything else is a fact about the user that you would be guessing, so ask once for the whole batch rather than field by field. Examples that came up: "previously applied to this company?", "relatives employed there?", exact award dates for certificates, school details. If the user says "answer on yourself", pick the truthful default and say what you entered in the final report.

Never enter a password, an Aadhaar or other government ID number, or a payment detail. Tell the user to sign in or type it themselves, then continue. Accepting an NDA or terms needs a clear yes; ask with one question.

Optional diversity surveys: choose "Choose not to disclose" where an answer is forced, and leave opt-in consent unticked. Untick "Follow company" on LinkedIn.

## By site

- **LinkedIn Easy Apply**: the resume step shows only an "Upload resume" button. Click it once so LinkedIn creates its hidden file input, then `find` the `(file)` element and use `file_upload` on that ref. Afterwards select the new radio at the top of the list. Page footers move: use `find` for the Next/Review/Submit ref instead of fixed coordinates, because a misplaced click once opened an education edit form. Required free-text answers (e.g. "why suitable") should use only facts from the CV.
- **Greenhouse** (e.g. Applix): plain form; `form_input` for fields and `file_upload` on the resume input. Leave "current salary" blank if unknown.
- **Cornerstone (csod.com)**: a guest form has 4 steps, but an existing account forces sign-in (the user must do it). The resume upload box only appears after deleting the old attachment; there are also cover-letter and "email approval" inputs, so check which input a ref belongs to. Dates use a calendar picker (click the icon). Uploading a CV re-parses it and rebuilds the work history, so re-check the form. Optional certificate and skill rows that demand dates or levels: delete rather than invent.
- **Naukri / Indeed / Internshala**: for searching only; each hides pay or needs account setup.

## Browser quirks

- If a tool says the tab group no longer exists, call `tabs_context_mcp` with `createIfEmpty: true` and reopen the URL. Closing the active tab drops the group.
- Screenshots time out on background tabs. Use `find`, `read_page` or short `javascript_tool` calls, or scroll the element into view first.
- `javascript_tool` output containing `=` or `&` patterns can be blocked as "cookie/query string data". Return text joined with ` | ` or `:` instead.
- The user may have more than one Chrome connected. If they say "use this device", call `switch_browser` and let them click Connect.

## More sites (learned 2026-11-19)

- **Ashby (jobs.ashbyhq.com, e.g. Notion)**: guest form, no account. The top "Autofill from resume" upload is a separate file input from the real "Resume" field: `find` the one labelled Resume. Autofill fills email and LinkedIn only. Location is a combobox: type the city, then click the option. Yes/No questions are buttons. Submitting shows "Your application was successfully submitted."
- **Eightfold careers (careers.micron.com)**: guest form. Uploading the resume parses it and overwrites name fields with garbage, so set contact fields AFTER the parse finishes (about 5 s), using the native value setter plus input/change events because `form_input` drops email, first name and phone values. Dropdowns are custom: click the input, then click the `[role=option]`; typing plus Enter does not select. Picking India adds legal-name and address fields. Required even when blank looks fine: address line 1, postal code, current base, variable payout and RSUs. A notice about Eightfold AI needs a clear yes before clicking I Agree. "Save my answers for future applications" is ticked by default; untick it.
- **LinkedIn "Apply" buttons** on jobs marked "Responses managed off LinkedIn" go through linkedin.com/safety/go/?url=...; decode the url parameter to find the real form.
- Screenshots and dropdown clicks fail when the form tab is not the selected tab. Open the form in a new tab (it becomes selected) and close the old one.

## Workday and Google (learned 2026-11-19)

- **Workday (NVIDIA, FactSet, Micron...)**: an account per company; offer "Sign in with LinkedIn" and let the user complete it. "How did you hear about us" is a search box: type, press Enter, then click the option (Escape loses the choice). Use `[data-automation-id]` selectors and the native value setter for text fields. Terms on the review page need the user's yes.
- **Google Careers**: the résumé box opens a native file picker the tools can't drive. Ask the user to upload `output/<cv.filename_prefix>_<slug>.pdf`, or (only with their OK) replace the picker with a JS hook that hands over a File built from the PDF. The profile carries old data (addresses, extra emails and phones): check every field before saving. Answer "personalise" and "Alphabet employment" questions only as the user said.
- **Closed postings**: LinkedIn "No longer accepting applications" or a career site that no longer lists the role: record it in `checkpoint.json open_items`, don't tailor.

## Learned 2026-11-20

- **Cornerstone (csod.com)**: step 4 "Consider me for other positions and allow my information to be searchable" is **pre-ticked**: untick it before Submit (missed once). Replacing the resume re-parses it, clears the address and turns certificates into education rows with no degree ("Degree is required"): delete those rows, re-enter the address. Step 3 diversity questions are forced: pick "Choose not to disclose". The NDA checkbox on step 2 needs its own yes.
- **Background tabs**: the user often keeps the dashboard tab selected, so screenshots and typed keys fail on the form tab. Drive forms with javascript_tool (native value setter + input/change/blur, click options via mousedown/mouseup/click); file_upload works on background tabs.
- **Oracle Candidate Experience**: email + emailed code (user types it). An old profile pre-fills stale phone, address, resume, cover letter and work history: fix them to match the CV. Comboboxes: set value, wait ~2 s, click `.cx-select__list-item` in the `aria-controls` listbox. Pages advance with `button.apply-flow-pagination__button[data-bind*=next]`.
- **Infosys careers**: untick "Auto-fill" before uploading (it overwrites the form); PAN/DOB come pre-saved from the profile (never type them); remove profile skills not on the CV; a Declaration dialog appears after APPLY (Accept).
- **LinkedIn Easy Apply (new UI)**: the dialog is in a shadow root. Hook `HTMLInputElement.prototype.click` for file inputs, click "Upload resume" through the shadow root, label the captured input, then `find` + `file_upload`. Numeric screening fields reject text ("7 LPA"): enter plain numbers such as 600000 for 6 LPA.

## Learned 2026-11-21 (remote jobs)

- **Workable (apply.workable.com)**: guest form (name, email, phone with +91 picker, resume, custom QA_ fields). Automated Submit (JS click and real click) hangs on "Submitting…" with no error and no confirmation email, so the bot check blocks it. Fill the form, then let the user click Submit. Decline the cookie banner first.
- **Ashby**: "Location" is a country combobox ("Country you're currently residing in"): type India with real keystrokes, then click the option in the `aria-controls` listbox. Yes/No questions are buttons; radios are clicked via `label[for=id]`. Confirmation email "Application Received" from no-reply@ashbyhq.com.
- **Dover (\*.dover.com/apply)**: guest form with an invisible Cloudflare Turnstile that passed by itself; the first file input is "Autofill from resume", the second is the real resume. Shows "Thanks for applying!" and emails from no-reply@send.dover.com.
- **We Work Remotely** hides the apply link behind a sign-up; find the company's own careers page instead (e.g. Elvoro → elvoro.dover.com).
- **Email applications**: draft the mail, attach the rendered PDF, and show both to the user before sending.
- Typing with the computer tool goes to the selected tab: keep the form tab in front (close finished tabs) before typing or clicking.

## Learned 2026-11-30

- **CVViz (jobs.cvviz.com)**: 3-step guest modal (upload, details, confirm). Upload parses the CV: fix the name split (use `name_first` / `name_last` from `application_answers`), set the +91 code via the searchable picker (type "91"), and full https LinkedIn/GitHub URLs. Submit shows a reCAPTCHA: hand it to the user.
- **Genesys Workday**: "Autofill with Resume" scrambles My Experience (empty company, roles merged, certificates as schools) and suggests untrue skills (Netscape, MS Access, Oracle Developer Suite). Rebuild every role from the CV and delete those skills. Month/year date boxes set by script look filled but fail validation on newly added rows: focus the month input with JS, then type. Questions: work auth, sponsorship (appears after the first answer), multi-country, relatives, desired base (numeric).
- **Check the workplace chip on the signed-in job page before tailoring**: LinkedIn's guest search with f_WT=2 returned On-site/Hybrid jobs as remote (5 of 6 on 2026-11-30). Also check "Application status" there: one company had already been applied to.

## Learned 2026-12-01

- **Pega careers (pega.com/about/careers/<id>)**: sign-in is email + emailed access code (user types it); the code step has a pre-ticked marketing opt-in, untick it. The form is pre-filled from the Pega profile; required "How did you learn about Pega?" → "Application – LinkedIn". Submit text agrees to the Privacy Policy, Terms of Use and Candidate Privacy Notice (needs the user's yes). Ends on "Thank you for applying to Pega".
- **Micron (Eightfold) again**: saved answers from an earlier application pre-fill most questions, but check salary fields against `checkpoint.json` (old base/expected differed). State is a required combobox that the parse leaves empty and only errors on Submit: type the state and click the option. The export-control citizenship question is required (No). EEO questions are optional: leave blank.

## Learned 2026-12-03

- **Check years on the employer's own page before tailoring**: LinkedIn showed no experience for Infosys "AI Application Engineer"; career.infosys.com listed 9-13 yrs (skipped). Infosys job pages render empty until signed in.
- **Accenture MyCareer (mycareer.accenture.com)**: "Apply for this job" opens a new window; remove `target` and click so it stays in the group tab. "You already have an active session" means sign out in that tab and re-open the apply link, then the user signs in. The profile pre-fills stale data (old address, 1-2 yrs, one employer, wrong university): fix each. The stepper skips the Address step even when Address Line 2 is empty; un-hide that step's `.mat-horizontal-stepper-content` (visibility/height) to edit it, use ng-select (focus input + mousedown on `.ng-select-container`, type, mousedown on `.ng-option`), then click that step's own Continue. Month pickers are read-only: open calendar, click year cell then month cell. Experience "Continue" shows a "declare your entire work history" dialog: add every CV role first (internships excluded). Review has 3 required consents (accuracy, privacy incl. future roles, AI screening) that need the user's yes. After Submit the page goes blank; mycareer.accenture.com home then shows "Thank you ... successfully submitted". A photo already on the profile skips Picture Upload.
- **Opella Workday**: "Apply Manually"; the account step and the step-4 Terms box are the user's (the permission check blocks ticking consents without an explicit yes). Questions: right to work (Yes), earliest start date (type into the Month spinbutton after focusing it with JS).
- **Naukri apply**: sends the profile resume, so upload the tailored PDF under a neutral filename first. A chatbot drawer asks screening questions one at a time (radio label + Save). The profile's total-experience field can be stale: compare it with `application_answers` and flag it.
- **Tark Innovation (tarkinnovations.com/careers)**: plain guest form, no consent; shows "Application received".
