# Masar · مسار — brand

**Name:** Masar (مسار, “path”). **Tagline:** *Your path to the exam* · «طريقك لحد الامتحان». Chosen on 16 Nov 2026 from five proposals
(Fahem, Masar, Zad, Mozaker, Nibras); the project was called StudyMate before. The chat assistant keeps its name, **Rafiq** (رفيق).

**Logo:** a path that climbs through study steps to a coral flag — the study plan and the exam countdown in one sign.
Files: `static/img/masar_icon.svg` (icon), `masar_logo.svg` (icon + Masar + مسار), `masar_logo_dark.svg` (for dark backgrounds).

## Colour palette — “Indigo Route”
| Role | Light | Dark mode | Used for |
|---|---|---|---|
| Primary (`--teal`, `--brand`) | `#3B4BC8` | `#8B96FF` | buttons, active menu, links, charts |
| Primary dark (`--teal-dark`) | `#26318F` | `#C9CEFF` | headings on cards, the logo text |
| Accent (`--accent`) | `#FF7A59` | `#FF8E70` | the flag, the exam countdown number, badges |
| Soft surface (`--teal-soft`) | `#EEF0FF` | `#22264A` | selected cards, review day, highlighted rows |
| Ink (`--ink`) | `#151A3D` | `#E9EBF8` | text |
| Background (`--bg`) / card | `#F4F5FB` / `#FFFFFF` | `#0F1124` / `#181B36` | page and cards |
The values live in `static/css/brand.css` (loaded last, so they win over the older theme files).

## Where the logo is used
| Place | What |
|---|---|
| Header of every page | icon + “Masar” / «مسار» (follows the interface language) |
| Sign-in and register pages | icon on the blue panel |
| Browser tab | `favicon` = the icon; theme colour `#3B4BC8` for phones |
| “Unlicensed copy” page, closed-site page, e-mails | the name and the primary colour |
| Reports, the presentation, the PDF, the demo video | logo on the cover and in the footer |
| Future: phone app icon (PWA), social preview image, certificates | the icon on the primary colour |
