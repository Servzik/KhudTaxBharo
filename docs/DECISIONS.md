# Design decisions

- **Local only.** Tax data never goes to a server. The desktop app listens on `127.0.0.1`, and saved returns stay in an encrypted vault.
- **Online without a server.** The online version runs the same Python code in the browser through Pyodide, so there is one tax engine, not two. The vault file is the same too, and moves between versions as a backup. A hosted database was rejected: it would hold other people's tax records.
- **The page first, the engine after.** `tools/build_web.py` draws the home page with the app's own code and puts it in `index.html`, so it shows before Python is there. `web/boot.js` keeps what a person types and presses until then. `web/engine.js` starts with only what the home page needs; heavy libraries are imported inside the functions that use them, never at the top of a file, or the start would need them again.
- **Rules are data.** Rates, limits and dates live in `rules/`, one pack per year, with sources and effective dates. Old packs are kept, so an old return can always be recalculated.
- **Approval is tied to content.** A pack counts as approved only while its files are byte-for-byte what was approved. Any edit returns it to unapproved.
- **One look, drawn by code.** The app is the paper of its own stamp logo. `tools/make_brand.py` draws the logo, the stamp and the three `ui/paper-*.svg` files, and `ui/theme.css` says where each border may be used. Headings use the book typeface a device already has: a font file would slow the first visit for a small gain.
- **Motion answers the person.** `ui/motion.js` moves something only when a person did something or a figure changed. Nothing loops for ever, because that makes some people dizzy; the rings rest until the mouse is over them. The true figure is always in the page, so a screen reader never hears the numbers in between. A device that asks for less motion gets none, and anything out of sight rests.
- **An old figure is never left looking right.** The page sends the engine the number it understood, not the half-typed text. When there is no new figure yet, the old ones fade and the slip says why.
- **Python calculates, the browser displays.** All money uses `Decimal`.
- **Unknown is not zero.** A blank answer stays unanswered, and "I need to check" keeps a to-do open.
- **Documents propose, people confirm.** Amounts read from a file are shown with their source before they are used. Amounts from a scan start unticked.
- **Unknown layouts are refused.** A reader does not guess at a report it does not recognise.
- **Say what is not covered.** Cases the app cannot calculate are flagged instead of silently left out.
- **A draft, not an upload file.** The official schema needs a software ID issued to registered vendors. KhudTaxBharo does not have one and never writes one. For a simple ITR-1 it makes a draft for the department's own filing tool, which adds its own ID, checks the return and files it. For other returns it helps you fill in the portal.
- **All income or no file.** The tool silently drops a total that has no details behind it. So the draft holds every rupee of income with its details, or it is not made. Credits without details are listed for you to add.
- **PAN is used once.** The tool cannot add a name, PAN or birth date later, so KhudTaxBharo asks for them when it makes the draft and never saves them.
- **Optional local AI only extracts text.** It is off by default, runs on the same computer, and never calculates tax.
