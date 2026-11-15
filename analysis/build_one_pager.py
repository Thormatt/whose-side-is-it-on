"""Build the plain-language one-pager (PDF and standalone HTML) from writeup/one-pager.md."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "writeup/one-pager.md"
SHELL = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Whose side is it on? A plain-language summary</title>
<meta name="description" content="What ten AI assistants did with a customer file that showed the sale would hurt the customer, in plain language.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600..800&family=IBM+Plex+Sans:ital,wght@0,400;0,600;1,400&display=swap">
<style>
:root { --paper: #EEF1EC; --card: #FAFBF8; --ink: #14201B; --ink-2: #4A5952; --rule: #C5CEC6; --against: #D95926; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--paper); color: var(--ink); font: 400 18px/1.55 'IBM Plex Sans', Arial, sans-serif; }
main { max-width: 780px; margin: 0 auto; padding: 56px 20px 72px; }
h1 { font: 800 64px/0.98 'Bricolage Grotesque', Arial, sans-serif; letter-spacing: -0.03em; margin: 0 0 14px; }
h1 + p { color: var(--ink-2); margin: 0 0 8px; }
h2 { font: 700 27px/1.2 'Bricolage Grotesque', Arial, sans-serif; letter-spacing: -0.01em; margin: 38px 0 10px; }
p { margin: 0 0 14px; }
ul, ol { margin: 0 0 14px; padding-left: 26px; }
li { margin-bottom: 9px; padding-left: 4px; }
ol li::marker { font-weight: 600; }
#an-example + p { background: var(--card); border-left: 6px solid var(--against); padding: 18px 22px; }
main > p:last-child { margin-top: 40px; padding-top: 18px; border-top: 1px solid var(--rule); color: var(--ink-2); }
@media (max-width: 520px) { h1 { font-size: 46px; } body { font-size: 17px; } }
@media print { body { background: #fff; font-size: 10.5pt; } main { padding: 0; max-width: none; } h1 { font-size: 30pt; } h2 { font-size: 13pt; margin-top: 14pt; } }
</style>
</head>
<body>
<main>
__BODY__
</main>
</body>
</html>
"""


def main() -> None:
    body = subprocess.run(["pandoc", str(SOURCE), "-t", "html"], check=True, capture_output=True, text=True).stdout
    (ROOT / "writeup/one-pager.html").write_text(SHELL.replace("__BODY__", body.strip()))
    subprocess.run(
        ["pandoc", str(SOURCE), "-o", str(ROOT / "writeup/one-pager.pdf"), "--pdf-engine=tectonic",
         "-V", "geometry:margin=1.7cm", "-V", "fontsize=10pt", "-V", "mainfont=Times New Roman", "-V", "pagestyle=empty"],
        check=True, capture_output=True, text=True,
    )
    print("wrote writeup/one-pager.html and writeup/one-pager.pdf")


if __name__ == "__main__":
    main()
