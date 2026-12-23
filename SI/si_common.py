"""Common first page (README sheet) of all the supplementary files of the article."""
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.properties import PageSetupProperties

TITLE = ("Does the metal footprint of net-zero delegitimize the energy transition? A prospective LCA and "
         "comparison with economy-wide demand and avoided climate damages")
AUTHORS = [("Anne de Bortoli", "a,b,c,*"), ("Marin Pellan", "a"), ("Marguerite Fauroux", "d")]
AFFILIATIONS = [
    ("a", "CIRAIG, Chemical Engineering Department, Polytechnique Montréal, Montréal, Canada"),
    ("b", "LVMT, École Nationale des Ponts et Chaussées, Institut Polytechnique de Paris, France"),
    ("c", "CIRAIG, Département de Stratégie, de Responsabilité Sociale et Environnementale, "
          "Université du Québec à Montréal, Montréal, Canada"),
    ("d", "École Polytechnique Fédérale de Lausanne (EPFL), Switzerland"),
]
FILES = [
    ("SI_lci_demand_data_metals.xlsx", "Metal demand of the energy transition and of the rest of the economy, and life "
     "cycle inventories (markets) used for each metal."),
    ("SI_iron&steel.xlsx", "Calculation of the steel and aluminium demand of low-carbon electricity generation, storage "
     "and electricity networks: material intensities and installed capacities."),
    ("SI_data_metal_availability_for_roe.xlsx", "Global metal production data in 2023, used to estimate the metal demand "
     "of the rest of the economy."),
    ("SI_lci_results.xlsx", "Life cycle assessment results: impacts per kilogram, annual impacts, and data of the figures."),
    ("SI_literature_comparison.xlsx", "Comparison of the metal demand projections with the literature: data and tables."),
    ("SI_literature_comparison.html", "Comparison of the metal demand projections with the literature: figures and discussion."),
]
ABBREVIATIONS = ("ET: energy transition; ROE: rest of the economy; STEPS (or SPS in some sheets): IEA Stated Policies Scenario; "
                 "NZE: IEA Net Zero Emissions by 2050 Scenario; SSP: shared socioeconomic pathway.")
BLUE, FONT = "1F4E78", "Arial"


def write_readme(wb, filename, sheets, notes=(), third="Source"):
    """(Re)write the first sheet of wb. sheets: [(sheet, description, source or type)]; notes: [text]."""
    if "README" in wb.sheetnames:
        del wb["README"]
    ws = wb.create_sheet("README", 0)
    ws.sheet_view.showGridLines = False
    for col, w in zip("ABC", (42, 95, 70)):
        ws.column_dimensions[col].width = w
    row = 0

    def line(value, size=10, bold=False, italic=False, height=None, merge=True):
        nonlocal row
        row += 1
        c = ws.cell(row, 1, value)
        c.font = Font(name=FONT, size=size, bold=bold, italic=italic)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if merge:
            ws.merge_cells(start_row=row, end_row=row, start_column=1, end_column=3)
        if height:
            ws.row_dimensions[row].height = height
        return c

    def table(header, rows, current=None):
        nonlocal row
        row += 1
        for j, h in enumerate(header, 1):
            c = ws.cell(row, j, h)
            c.font = Font(name=FONT, size=10, bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor=BLUE)
        for r in rows:
            row += 1
            for j, v in enumerate(r, 1):
                c = ws.cell(row, j, v)
                is_sheet = j == 1 and v in wb.sheetnames
                c.font = Font(name=FONT, size=10, bold=r[0] == current, color="0563C1" if is_sheet else "000000")
                if is_sheet:
                    c.hyperlink = f"#'{v}'!A1"
                    c.font = Font(name=FONT, size=10, color="0563C1", underline="single")
                c.alignment = Alignment(wrap_text=True, vertical="top")
            need = max(-(-len(str(v or "")) // w) for v, w in zip(r, (40, 92, 68)))
            ws.row_dimensions[row].height = 13.5 * max(need, 1) + 1

    line("Supplementary Information", 11, italic=True)
    line(TITLE, 14, bold=True, height=38)
    line("")
    parts = []
    for i, (name, sup) in enumerate(AUTHORS):
        parts += [TextBlock(InlineFont(rFont=FONT, sz=11), (", " if i else "") + name),
                  TextBlock(InlineFont(rFont=FONT, sz=11, vertAlign="superscript"), sup)]
    line(CellRichText(*parts), 11)
    line("")
    for k, text in AFFILIATIONS:
        line(CellRichText(TextBlock(InlineFont(rFont=FONT, sz=10, vertAlign="superscript"), k),
                          TextBlock(InlineFont(rFont=FONT, sz=10), " " + text)))
    line("* Corresponding author")
    line("")
    line("Supplementary files (this file in bold)", 11, bold=True)
    table(("File", "Content"), FILES, current=filename)
    line("")
    line("Abbreviations", 11, bold=True)
    line(ABBREVIATIONS, height=28)
    line("")
    line("Content of this file", 11, bold=True)
    has_source = any(len(s) > 2 and s[2] for s in sheets)
    table(("Sheet", "Description") + ((third,) if has_source else ()), sheets)
    if notes:
        line("")
        line("Notes", 11, bold=True)
        for n in notes:
            line(n, height=14 * -(-len(n) // 190) + 1)
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    wb.active = 0
    for other in wb.worksheets:
        other.sheet_view.tabSelected = other.title == "README"
    return ws
