#!/usr/bin/env python3
"""Generate branded SuqSphere x Alternative Bank partnership PDF."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fpdf import FPDF

LOGO_PATH = Path("/Users/apple/suqproject/suqsphere-mobile/assets/newlogo.png")
OUTPUT_PATH = Path.home() / "Downloads" / "Suqsphere_Alternative_Bank_Partnership_Market_Opportunity.pdf"

BRAND_BROWN = (75, 50, 50)
BRAND_YELLOW = (254, 227, 103)
BRAND_CREAM = (246, 246, 246)
TEXT_DARK = (33, 33, 33)
TEXT_MUTED = (85, 85, 85)
WHITE = (255, 255, 255)


def _safe(text: str) -> str:
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "-",
        "\u20a6": "NGN ",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


class PartnershipPDF(FPDF):
    def __init__(self) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(18, 18, 18)

    def header_band(self) -> None:
        self.set_fill_color(*BRAND_BROWN)
        self.rect(0, 0, 210, 34, style="F")
        self.set_fill_color(*BRAND_YELLOW)
        self.rect(0, 34, 210, 2.5, style="F")

        if LOGO_PATH.exists():
            self.image(str(LOGO_PATH), x=16, y=7, w=20)

        self.set_xy(40, 10)
        self.set_font("Helvetica", "B", 15)
        self.set_text_color(*WHITE)
        self.cell(0, 7, _safe("SUQSPHERE"), ln=True)

        self.set_x(40)
        self.set_font("Helvetica", "", 9)
        self.set_text_color(*BRAND_YELLOW)
        self.cell(0, 5, _safe("Community Commerce Ecosystem"), ln=True)

        self.set_y(42)

    def section_title(self, title: str) -> None:
        if self.get_y() > 250:
            self.add_page()
            self.header_band()
        self.ln(3)
        self.set_fill_color(*BRAND_BROWN)
        self.set_text_color(*WHITE)
        self.set_font("Helvetica", "B", 11)
        self.cell(0, 8, _safe(f"  {title}"), ln=True, fill=True)
        self.ln(2)

    def body(self, text: str, bold: bool = False) -> None:
        self.set_font("Helvetica", "B" if bold else "", 10)
        self.set_text_color(*TEXT_DARK)
        self.multi_cell(0, 5.5, _safe(text))
        self.ln(1)

    def bullet(self, text: str) -> None:
        self.set_font("Helvetica", "", 10)
        self.set_text_color(*TEXT_DARK)
        x = self.get_x()
        self.set_fill_color(*BRAND_YELLOW)
        self.rect(x + 1, self.get_y() + 2, 2.5, 2.5, style="F")
        self.set_x(x + 6)
        self.multi_cell(0, 5.5, _safe(text))
        self.ln(0.5)

    def metric_row(self, label: str, value: str) -> None:
        y = self.get_y()
        if y > 265:
            self.add_page()
            self.header_band()
        self.set_font("Helvetica", "", 9.5)
        self.set_text_color(*TEXT_MUTED)
        self.cell(58, 7, _safe(label), border=0)
        self.set_font("Helvetica", "B", 9.5)
        self.set_text_color(*BRAND_BROWN)
        self.cell(0, 7, _safe(value), ln=True)
        self.set_draw_color(230, 230, 230)
        self.line(18, self.get_y(), 192, self.get_y())
        self.ln(1)

    def growth_table(self) -> None:
        headers = ["Year", "Registered Users", "Active Merchants & Artisans", "Annual Transaction Volume"]
        rows = [
            ["Year 1", "5,000", "500", "NGN 300 million"],
            ["Year 2", "20,000", "2,000", "NGN 1.2 billion"],
            ["Year 3", "50,000+", "5,000+", "NGN 3 billion+"],
        ]
        col_w = [22, 38, 58, 54]
        self.set_font("Helvetica", "B", 9)
        self.set_fill_color(*BRAND_BROWN)
        self.set_text_color(*WHITE)
        for i, h in enumerate(headers):
            self.cell(col_w[i], 8, _safe(h), border=1, align="C", fill=True)
        self.ln()
        self.set_font("Helvetica", "", 9)
        self.set_text_color(*TEXT_DARK)
        fill = False
        for row in rows:
            if fill:
                self.set_fill_color(*BRAND_CREAM)
            else:
                self.set_fill_color(*WHITE)
            for i, cell in enumerate(row):
                self.cell(col_w[i], 8, _safe(cell), border=1, align="C", fill=True)
            self.ln()
            fill = not fill
        self.ln(2)

    def footer_block(self) -> None:
        self.set_y(-22)
        self.set_fill_color(*BRAND_CREAM)
        self.rect(0, 275, 210, 22, style="F")
        self.set_draw_color(*BRAND_YELLOW)
        self.line(0, 275, 210, 275)
        self.set_y(278)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*TEXT_MUTED)
        self.cell(
            0,
            4,
            _safe(
                f"Confidential - Prepared for Alternative Bank  |  {datetime.now().strftime('%B %Y')}  |  suqsphere.com"
            ),
            align="C",
            ln=True,
        )


def build_pdf() -> Path:
    pdf = PartnershipPDF()
    pdf.add_page()
    pdf.header_band()

    pdf.set_font("Helvetica", "B", 17)
    pdf.set_text_color(*BRAND_BROWN)
    pdf.multi_cell(0, 8, _safe("Market Opportunity & Strategic Partnership Case"))
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(*TEXT_MUTED)
    pdf.cell(0, 6, _safe("Prepared for Alternative Bank"), ln=True)
    pdf.ln(4)

    pdf.section_title("Current Traction")
    pdf.body(
        "SuqSphere is a community commerce ecosystem connecting buyers, sellers, artisans, "
        "service providers, and financial partners. The platform currently has approximately "
        "1,500 registered users and has demonstrated its ability to execute community-based "
        "commerce campaigns."
    )
    pdf.body(
        "A recent Eid al-Adha (Ileya) campaign facilitated approximately NGN 75 million in "
        "transaction volume while serving more than 120 customers across South-West Nigeria."
    )
    pdf.metric_row("Registered users", "~1,500")
    pdf.metric_row("Ileya campaign volume", "NGN 75 million")
    pdf.metric_row("Ileya customers served", "120+")
    pdf.metric_row("Primary geography", "South-West Nigeria")

    pdf.section_title("Artisan & Marketplace Opportunity")
    pdf.body(
        "SuqSphere serves both merchants and artisans through its marketplace and gig ecosystem. "
        "Artisans can create profiles, showcase their skills, receive job requests, and "
        "participate in gig opportunities, while merchants gain access to a digital marketplace "
        "and community commerce network."
    )
    pdf.body(
        "Nigeria's artisan and informal business sector represents one of the largest segments "
        "of the economy, creating a substantial opportunity for digital inclusion, commerce "
        "enablement, and access to ethical financial services."
    )

    pdf.section_title("Shared Ethical Finance Vision")
    pdf.body(
        "SuqSphere and Alternative Bank share a common commitment to ethical, non-interest "
        "financial principles. This alignment creates a unique opportunity to serve underserved "
        "Muslim communities, ethical-business operators, artisans, traders, and SMEs seeking "
        "financial solutions consistent with their values."
    )
    pdf.body(
        "Through this partnership, SuqSphere can become a distribution channel for ethical "
        "financial products while Alternative Bank can deepen its reach within community "
        "commerce networks across Nigeria."
    )

    pdf.section_title("Projected Growth")
    pdf.body("Illustrative three-year growth trajectory with partnership support:")
    pdf.growth_table()

    pdf.section_title("Strategic Value to Alternative Bank")
    bullets = [
        "Access to a growing community of merchants, artisans, SMEs, and consumers.",
        "Customer acquisition through wallet onboarding and financial services adoption.",
        "Increased transaction processing volume and ecosystem liquidity.",
        "Deposit mobilization through wallet funding and merchant settlements.",
        "Expansion of ethical banking services within Muslim communities and values-driven customer segments.",
        "Brand visibility through community commerce campaigns and trade events.",
    ]
    for item in bullets:
        pdf.bullet(item)

    pdf.section_title("Long-Term Vision")
    pdf.body(
        "SuqSphere aims to become Africa's leading community commerce ecosystem by connecting "
        "local businesses, artisans, financial institutions, and everyday consumers through "
        "technology-driven trade and trusted partnerships."
    )
    pdf.body(
        "Together, SuqSphere and Alternative Bank can accelerate financial inclusion, empower "
        "artisans and SMEs, and build one of Nigeria's strongest ethical commerce and finance "
        "ecosystems.",
        bold=False,
    )

    pdf.footer_block()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(OUTPUT_PATH))
    return OUTPUT_PATH


if __name__ == "__main__":
    path = build_pdf()
    print(f"Saved: {path}")
