import re

import math
import pandas as pd
import streamlit as st

from io import BytesIO
INPUT_HELP = {'P': 'Load transferred by the column before applying a load factor.', 'sbc': 'Maximum gross pressure allowed by the soil investigation.', 'cx': 'Column dimension parallel to footing length.', 'cy': 'Column dimension parallel to footing breadth.', 'L': 'Total footing length in X direction.', 'B': 'Total footing width in Y direction.', 'D': 'Total concrete thickness from top to bottom.', 'density': 'Weight of one cubic metre of concrete.', 'extra': 'Additional uniform permanent load per square metre, excluding footing concrete.', 'fck': 'Characteristic concrete compressive strength; 25 means M25.', 'fy': 'Characteristic steel yield strength; 415 means Fe415.', 'cover': 'Clear distance from bottom concrete surface to nearest steel surface.', 'px': 'Diameter of bars running along length, in the lowest layer.', 'py': 'Diameter of bars running along breadth, above X bars.', 'sx': 'Centre-to-centre gap between bars running along X, measured across Y. 150 mm means 15 cm.', 'sy': 'Centre-to-centre gap between bars running along Y, measured across X.', 'gamma': 'Illustrative factor multiplying service column load.', 'tx': 'Enter independently verified concrete shear strength for X steel percentage and grade; zero leaves check pending.', 'ty': 'Enter independently verified concrete shear strength for Y steel percentage and grade; zero leaves check pending.', 'SBC': 'Maximum gross pressure allowed by the soil investigation.'}

# FOUNDAX AI V2: one self-contained page. The exact workbook template is embedded
# so Streamlit Cloud needs no additional Excel file or external download.
import base64
from openpyxl import load_workbook
from openpyxl.workbook.properties import CalcProperties

_TABLE19 = [[0.15, 0.28, 0.29, 0.29, 0.29, 0.3], [0.25, 0.36, 0.36, 0.37, 0.37, 0.38], [0.5, 0.48, 0.49, 0.5, 0.5, 0.51], [0.75, 0.56, 0.57, 0.59, 0.59, 0.6], [1, 0.62, 0.64, 0.66, 0.67, 0.68], [1.25, 0.67, 0.7, 0.71, 0.73, 0.74], [1.5, 0.72, 0.74, 0.76, 0.78, 0.79], [1.75, 0.75, 0.78, 0.8, 0.82, 0.84], [2, 0.79, 0.82, 0.84, 0.86, 0.88], [2.25, 0.81, 0.85, 0.88, 0.9, 0.92], [2.5, 0.82, 0.88, 0.91, 0.93, 0.95], [2.75, 0.82, 0.9, 0.94, 0.96, 0.98], [3, 0.82, 0.92, 0.96, 0.99, 1.01]]
_TABLE20 = [2.8, 3.1, 3.5, 3.7, 4]

def table19_strength(grade, steel_percent):
    """IS 456:2000 Table 19 selected grades; linear interpolation."""
    j = [20, 25, 30, 35, 40].index(int(grade)) + 1
    p = min(3.0, max(0.15, float(steel_percent)))
    for lo, hi in zip(_TABLE19, _TABLE19[1:]):
        if p <= hi[0]:
            return lo[j] + (p-lo[0]) * (hi[j]-lo[j]) / (hi[0]-lo[0])
    return _TABLE19[-1][j]


def build_dynamic_footing_excel(values, use_example_data=False):
    """Retain all formulas/styles; transfer only submitted web inputs."""
    wb = load_workbook(BytesIO(base64.b64decode(_WORKBOOK_TEMPLATE)))
    ws = wb["Footing Calculator"]
    input_names = ("P","SBC","L","B","cx","cy","D","density","extra",
                   "fck","fy","cover","px","py","sx","sy","gamma")
    for row, key in enumerate(input_names, 8):
        ws.cell(row, 4).value = values[key]
    if not use_example_data:
        # Do not turn illustrative soil/mix/drawing inputs into real site data.
        for row in list(range(26,35)) + list(range(36,43)) + list(range(52,68)) + list(range(70,73)):
            ws.cell(row, 4).value = None
        ws["B5"] = "Edit yellow cells; enter actual verified soil and detailing data."
    # Existing web workflow is concentric only; moment inputs may be edited in Excel.
    ws["D68"], ws["D69"] = 0, 0
    wb.calculation = CalcProperties(calcMode="auto", fullCalcOnLoad=True,
                                    forceFullCalc=True, calcOnSave=True)
    out = BytesIO()
    wb.save(out)
    return out.getvalue()


_WORKBOOK_TEMPLATE = (
    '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'
    'U7qLe+ubt9B3N0NtnBMVPLgDs/pdvRVDmpjXXcW5t8l117aGY880LcdzBCuJpbyi6orQtceRcngQBttu//F3it3uRXa7mm+4JLvd'
    'yrlnuM/EbqXQh5DqshuHCN4VnMfsU8Tj8AK1cfkNsRWBAZCRQVDb60ltFAIhKkhQm5jGFUMh1qg/tb3PSW2vP7W9i9T2NN/wSGp7'
    'ktreM1FbKZIjpLrUxjGOV+WpSraOeSDOGDwS8WCiNA7gSOHOrgrTetxvU4XCN0Ttvk34V0/BJ5Y/iMaJgZvn1HStGHgxm8TThyNj'
    '5Bhjw6n/JZxwqsq9lnJLtzzX0F3Lcse6i/f0S8p8xKywqutyhuFjzTfIwIxReqpvfGP8TGtwcczhMsWFVPcsnn6O4j+zuyBjYXTm'
    '1AOh4J9/xe5EKX4awMaOZimsynPUwDlRP8hzPHfXGi7O3c1giT40HcuVC3Dxb7WM7vBcVflIP+G5a7iWPnIda+zolo7X4ZT9KKLX'
    'laGJbuqab5JBFVMGVUz9eaZyUymmIqS6PMcBhx92O56x9wo0x+X/+Ve8TJHiijQ3+tEcBVSI+n0TfIy2+y3L4+BOch1P5nX5Z5nM'
    'VZWPmpO5MbShtiVlLpLVxkVWG5pvGiSrDclq45lYrRQHElJdVuNYSTVt57tgLfwLwbo8cgInt1tCQ07M3jAYZBDLFCmtzGsUDSLq'
    'B3hNTN7mc07e5mfltdmT1+ZFXpuab5okr03Ja/OZeK0U2hJSXV7j+M97xGs4n90SGnJiurZ68bpX9GeGWjgn6vd2n6wfROOa6xJM'
    'bMUo16gZ5dKHY9PRx6Zhubo5diwHuwaVdbdcg0PsX1pS5iJ5bV3ktaX5pkXy2pK8tp6J10rhOiHV5TUOtPlxvM+LLChDm+KYKNuU'
    'ByEws7GOX3+ZYWrDcJ0xxA4TKd3pq3/95W+Y2yheR9Tw9vx+eVEXa7NuYjRnZjwifVy0Ej5bckk1mIjk1g8iuTkRW0FzRHJzVDk7'
    'zNEzcdNWuXcgpLrctHGU1Ryyd2kUl0f669NrkTgOn7MveHU9BJ8xaChsXs9C6FSi7RDrDNVzjsBFDbbC9D5El/WzrPZVrWOgDV52'
    'UwpzCamuYZ0LhxlyYd51+sDF/WZsSqxi/a+/wDDURMp3zgPjMU9FawgnKWrknKhhayWKR73T5zxiy/VPvJ99QmV3L9OcWSzCI0pZ'
    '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'
    'PlYyO/JN1OCp2f1DirE661iYlnMoz8WMEuUPYnOzX4sTaLGM9RJWHkMrI3QK0Rmq+ByBCwT6CFwicNUCu1+lUPIGCKmOlRF4i8AJ'
    'AqcInCFwjsAFAn0ELhG4aoFdqxgqlzKEVNcqcg97yj1vyF6GYSQG7pF+4rM5PBGHUIJ1IWi5k9su8fUOSLyG+qaBETqF6AzVek7V'
    'etyqdSwmpuPKBF9zg0/1IbqE6KqNdjun/ozR+c5Bm90a1KnETvzjLhVHINg6Dgjn1VGxUvhbinfC39+kIRfnXOFut98zZqitc6qt'
    '74R79v6hODopiQvmtYJL4a/qcOQh3RhxMF5ZW/N00cizhvZobOiuMTI9uzpb0ol8EdYiAl+1NB34sk3Nt8lLuLZZXQizn+kSrm0p'
    '0Rvt6muws5KuJpdNxjkrz7xdydRHdBTsqL+l6ekKZ6S0qXyz+MQ8oZ3kN/IsUI0F/MYXzWsFFxnZvPfh2VW0of4fZKSvrNrsT3ar'
    'F9kvHmeyLc23yeNMtiXJ/kzHmeyREtmRP6UGCbJLhq/TpCC8d7dHte2XAYe2nEjx0yN7xNUBQvmHe/JoOGrlnGrlrXBnlFu0NCu+'
    'CqNM3OgSp1/KJG75Q0Ac46v1tb1QkJvNAzDfkUFKv63xDNeb+Vc9rzWK8DBaEjb8P5jqly76LuyR5tvkRV979F9yaBuS871u/Kp4'
    'D21bie3wI3CEp0jmDj9kUz6buO+ouaVjs/6gEdN6n0TDhHYqcx9q5vxCM4OPwil/7hBzreAiG5tHScdDy8UnulTVjVuJi8nECv1M'
    'tKrFz1Da1nybTCVsy1TCtv1Ms7ejxGfk9KtBoqPF95wvp3g6aj65m0qwGR5Fw98omhK6iXgTauOcauMkfeIxu2L8YyHOgIRy0iY/'
    'vVTruTxnjy3FOVvxZNu4ubT3iFuqpKWIj2zU8mdY7Wi+TZ48sx05PzuffX52lfiMfKs1eNrXb/bbO15eHQhFr18d+vwuyIj9JT5/'
    'Bs8YTKSwoHRz40+oSLFzfIZaNKda1GGvGKbrdE+ESGs1CuQ1FckLr1g3T2HDazbLnlZZ1fJneOpqvk1ep7ZlBmDb/ew89ZR4ijzS'
    'NYh79fKMi8/e/fOv8DuJEyl+Sk+v19SK3NHnm3GuCYu6qAIhR4qEVMznO259gQAmclr2ss2qlj5DUU/zbTKTr11+nuvGt73PTtGx'
    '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'
    'dXRmLTgiPz48UmVsYXRpb25zaGlwcyB4bWxucz0iaHR0cDovL3NjaGVtYXMub3BlbnhtbGZvcm1hdHMub3JnL3BhY2thZ2UvMjAw'
    'Ni9yZWxhdGlvbnNoaXBzIj48UmVsYXRpb25zaGlwIFR5cGU9Imh0dHA6Ly9zY2hlbWFzLm9wZW54bWxmb3JtYXRzLm9yZy9vZmZp'
    'Y2VEb2N1bWVudC8yMDA2L3JlbGF0aW9uc2hpcHMvb2ZmaWNlRG9jdW1lbnQiIFRhcmdldD0iL3hsL3dvcmtib29rLnhtbCIgSWQ9'
    'IlIzYzFjYzJlZGIzMDM0ZWMzIiAvPjwvUmVsYXRpb25zaGlwcz5QSwMEFAAAAAgAOJ6QXe7+iAVBAQAAzwQAABoAAAB4bC9fcmVs'
    'cy93b3JrYm9vay54bWwucmVsc83UMW7DIBgF4KtY7DXGBoyrOFm6dE1zAQw/thUbLENa52wdeqReoWpTVbjq0CVSFoaH9PTxBt5f'
    '3za7ZRySZ5h972yNSJqhBKxyurdtjU7B3Am02272MMjQO+u7fvLJMg7W16gLYbrH2KsORulTN4FdxsG4eZTBp25u8STVUbaA8yzj'
    'eI470LozOZwn+E+jM6ZX8ODUaQQb/ijGPpwH8Cg5yLmFUCO8DN9ZuowDSh51jfbEVFJyQsAQQbOMoQRfDRQ6GGHt+YouJ4lUTSkb'
    'oQ3wUue04fKaKt/JGfRTmHvb/l4rvop4jAvGOGGM0Ypy2VyT9+Lmo+8Awpr2E38+ACDE6+UsKxqhOTQip6a4BV4e8VROuRaEEl0p'
    '2hh+A7wi4pm8KBQBXdBS0obpG+DRiFeUpSjKihgOhtLysh5efUvbD1BLAwQUAAAACAA4npBdw8UgKCIBAADuBAAAEwAAAFtDb250'
    'ZW50X1R5cGVzXS54bWzNlMFKAzEQhl9lyVWatFVEpNse1KsK+gIhO7sbmkxCZrpun82Dj+QrSFMpIsJS3EIvmcvk/77/Mp/vH4tV'
    '713RQSIbsBQzORUFoAmVxaYUG64nN2K1XLxuI1DRe4dUipY53ipFpgWvSYYI2HtXh+Q1kwypUVGbtW5AzafTa2UCMiBPeJchlot7'
    'qPXGcfHQM+Ae23snirv93g5VCh2js0azDag6rH5BJqGurYEqmI0HZEkxga6oBWDvZJ7Sa4sXOVj9yUzg6DjodyuZwOUdam2kA+Kp'
    'g5RsBcWzTvyoPZRC9U4Rbx2QHLlhDh1Ccwse9u/s3wI5ZrBsqxNUL5wsNqN3/pk9JPIW0jp/JJXHbGSZQ/6xIvNzEbk8F5Grk4uo'
    'fL2WX1BLAQIUAxQAAAAIADiekF1rFKFjZAEAAHYDAAAPAAAAAAAAAAAAAACkgQAAAAB4bC93b3JrYm9vay54bWxQSwECFAMUAAAA'
    'CAA4npBdxjQgKa0DAABxLgAADQAAAAAAAAAAAAAApIGRAQAAeGwvc3R5bGVzLnhtbFBLAQIUAxQAAAAIADiekF3cQG8aBgMAANAN'
    'AAATAAAAAAAAAAAAAACkgWkFAAB4bC90aGVtZS90aGVtZTEueG1sUEsBAhQDFAAAAAgAOJ6QXQ0euehlAAAAcwAAABQAAAAAAAAA'
    'AAAAAKSBoAgAAHhsL3NoYXJlZFN0cmluZ3MueG1sUEsBAhQDFAAAAAgAOJ6QXXioIeUSIAAAFb8AABgAAAAAAAAAAAAAAKSBNwkA'
    'AHhsL3dvcmtzaGVldHMvc2hlZXQxLnhtbFBLAQIUAxQAAAAIADiekF0sy75qoi4AAHE0AQAYAAAAAAAAAAAAAACkgX8pAAB4bC93'
    'b3Jrc2hlZXRzL3NoZWV0Mi54bWxQSwECFAMUAAAACAA4npBdIWQMy+0OAAC3VQAAGAAAAAAAAAAAAAAApIFXWAAAeGwvd29ya3No'
    'ZWV0cy9zaGVldDMueG1sUEsBAhQDFAAAAAgAOJ6QXeZ/lJ+uKwAAM6YAABgAAAAAAAAAAAAAAKSBemcAAHhsL3dvcmtzaGVldHMv'
    'c2hlZXQ0LnhtbFBLAQIUAxQAAAAAADiekF0EEhSFKAEAACgBAAALAAAAAAAAAAAAAACkgV6TAABfcmVscy8ucmVsc1BLAQIUAxQA'
    'AAAIADiekF3u/ogFQQEAAM8EAAAaAAAAAAAAAAAAAACkga+UAAB4bC9fcmVscy93b3JrYm9vay54bWwucmVsc1BLAQIUAxQAAAAI'
    'ADiekF3DxSAoIgEAAO4EAAATAAAAAAAAAAAAAACkgSiWAABbQ29udGVudF9UeXBlc10ueG1sUEsFBgAAAAALAAsA1QIAAHuXAAAA'
    'AA=='
)

# Theory is intentionally independent of the submitted calculation form.
_THEORY_TOPICS = [{'section': '1. Foundation fundamentals', 'topic': 'What is a foundation?', 'explanation': 'A foundation is the lowest structural component that transfers the building load to the ground. It spreads the load so stresses and movements remain acceptable. A footing is one type of foundation.', 'formula': '—', 'variables': '—', 'reference': 'IS 1904:2021; IS 456:2000 cl. 34.1', 'latex': ''}, {'section': '1. Foundation fundamentals', 'topic': 'Shallow vs deep foundation', 'explanation': 'Shallow foundations transfer load to soil relatively close to the ground surface. Deep foundations transfer load to deeper strata. Df/B ≤ 1 is a common teaching heuristic, not a universal classification rule.', 'formula': 'Df/B', 'variables': 'Df = foundation base depth (m)\nB = smaller footing width (m)', 'reference': 'IS 1904:2021; FHWA GEC 6', 'latex': '\\frac{D_f}{B}'}, {'section': '1. Foundation fundamentals', 'topic': 'Types of shallow foundation', 'explanation': 'Isolated: supports one column. Combined: supports two or more columns. Strip: supports a wall or row of loads. Strap: separate pads linked by a balancing beam. Raft: a large common slab supporting many columns.', 'formula': '—', 'variables': '—', 'reference': 'IS 1904:2021; FHWA shallow foundation guidance', 'latex': ''}, {'section': '1. Foundation fundamentals', 'topic': 'Isolated footing and its forms', 'explanation': 'An isolated pad spreads load from one column. It can be rectangular, square, circular, sloped or stepped. FOUNDAX uses a centrally loaded rectangular pad of uniform concrete thickness; a square is the special case L = B.', 'formula': '—', 'variables': 'L = footing length (m)\nB = footing width (m)', 'reference': 'IS 456:2000 cl. 34', 'latex': ''}, {'section': '1. Foundation fundamentals', 'topic': 'When isolated footings are suitable', 'explanation': 'Usually appropriate for separated columns and soil having adequate bearing resistance and tolerable settlement. Property boundaries, overlapping pads, large moments, weak strata or unstable ground may require another foundation system.', 'formula': '—', 'variables': '—', 'reference': 'IS 1904:2021; FHWA GEC 6', 'latex': ''}, {'section': '1. Foundation fundamentals', 'topic': 'Parts of a footing', 'explanation': 'Column/pedestal brings load down. RCC pad spreads load. Bottom bars resist tension from upward soil pressure. Clear cover protects bars; optional blinding concrete provides a clean level working surface.', 'formula': '—', 'variables': 'RCC = reinforced cement concrete\nPCC = plain cement concrete', 'reference': 'IS 456:2000 cl. 26, 34', 'latex': ''}, {'section': '2. Soil investigation and bearing capacity', 'topic': 'Subsurface investigation', 'explanation': 'Boreholes, sampling, SPT/CPT, groundwater observations and lab tests identify soil layers and variability. A geotechnical report should state allowable pressure, settlement criteria and the conditions for which they apply.', 'formula': '—', 'variables': 'SPT = Standard Penetration Test\nCPT = Cone Penetration Test', 'reference': 'IS 1892:2021; IS 1904:2021', 'latex': ''}, {'section': '2. Soil investigation and bearing capacity', 'topic': 'Soil shear strength (Mohr–Coulomb)', 'explanation': 'Drained effective-stress shear strength combines cohesion and friction. Short-term undrained clay analysis requires a compatible total-stress approach. Do not mix drained and undrained parameters.', 'formula': 'τf = c′ + σ′n tan φ′', 'variables': 'τf = shear strength (kPa)\nc′ = effective cohesion (kPa)\nσ′n = effective normal stress (kPa)\nφ′ = friction angle (degrees)', 'reference': 'Soil mechanics; IS 6403:1981', 'latex': "\\tau_f=c'+\\sigma'_n\\tan\\phi'"}, {'section': '2. Soil investigation and bearing capacity', 'topic': 'Effective stress and water table', 'explanation': 'Pore water reduces effective stress. Submerged unit weight is relevant below the water table. Use field groundwater and soil data; seasonal water and seepage can change bearing resistance.', 'formula': 'σ′ = σ − u; γ′ = γsat − γw', 'variables': 'σ′ = effective stress (kPa)\nσ = total stress (kPa)\nu = pore-water pressure (kPa)\nγ′, γsat, γw = submerged, saturated and water unit weights (kN/m³)', 'reference': 'IS 6403:1981 cl. 5.1.2.4', 'latex': "\\sigma'=\\sigma-u,\\qquad\\gamma'=\\gamma_{sat}-\\gamma_w"}, {'section': '2. Soil investigation and bearing capacity', 'topic': 'Soil bearing failure modes', 'explanation': 'General shear: a well-defined mechanism in dense/stiff soil. Local shear: partial development of the mechanism. Punching in soil: penetration into compressible soil. Soil punching is different from punching shear of the concrete pad.', 'formula': '—', 'variables': '—', 'reference': 'IS 6403:1981 cl. 4–5', 'latex': ''}, {'section': '2. Soil investigation and bearing capacity', 'topic': 'Ultimate, safe and allowable bearing pressure', 'explanation': 'Ultimate pressure corresponds to a soil bearing failure condition. Safe shear bearing pressure uses a factor of safety. Allowable pressure must also satisfy settlement and other geotechnical requirements. Match gross or net definitions on both sides of any comparison.', 'formula': 'qnet,safe = qnet,ult / FS', 'variables': 'qnet,safe = net safe shear pressure (kPa)\nqnet,ult = net ultimate pressure (kPa)\nFS = factor of safety (dimensionless)', 'reference': 'IS 6403:1981 cl. 3, 5; IS 1904:2021', 'latex': 'q_{net,safe}=\\frac{q_{net,ult}}{FS}'}, {'section': '2. Soil investigation and bearing capacity', 'topic': 'IS 6403 general shear bearing equation', 'explanation': 'The three terms represent contributions of cohesion, surcharge and soil weight. FOUNDAX uses a simplified centered vertical loading model with shape, depth and water corrections; not an all-soil or eccentric capacity analysis.', 'formula': 'qnet,ult = c′Nc sc dc ic + q′(Nq−1)sq dq iq + 0.5γ B Nγ sγ dγ iγ W′', 'variables': 'Nc,Nq,Nγ = bearing factors\nsc,sq,sγ = shape factors\ndc,dq,dγ = depth factors\nic,iq,iγ = inclination factors\nq′ = effective surcharge (kPa)\nγ = soil unit weight (kN/m³)\nB = shorter width (m)\nW′ = water correction', 'reference': 'IS 6403:1981 cl. 5.1.2, Tables 1–2', 'latex': "q_{net,ult}=c'N_cs_cd_ci_c+q'(N_q-1)s_qd_qi_q+\\tfrac12\\gamma BN_\\gamma s_\\gamma d_\\gamma i_\\gamma W'"}, {'section': '2. Soil investigation and bearing capacity', 'topic': 'Shape, depth and water corrections', 'explanation': 'Shape factors account for plan geometry; depth factors reflect embedment and verified backfill; inclination factors depend on loading. The water reduction in the soil-weight term is 0.5 at/above the base, 1 when at/below Df+B, with interpolation in between under the stated code model.', 'formula': 'W′ = 0.5 + 0.5(Dw−Df)/B (between Df and Df+B)', 'variables': 'Dw = groundwater depth (m)\nDf = base depth (m)\nB = smaller width (m)\nW′ = dimensionless correction', 'reference': 'IS 6403:1981 cl. 5.1.2.1–5.1.2.4', 'latex': "W'=0.5+0.5\\frac{D_w-D_f}{B}\\quad(D_f<D_w<D_f+B)"}, {'section': '3. Loads, dimensions and settlement', 'topic': 'Dead, imposed and environmental loads', 'explanation': 'Dead load is permanent weight. Imposed/live load is variable occupancy or use. Wind, earthquake, uplift and horizontal actions can change moments and reactions. Service loads govern soil-pressure/settlement screening; factored loads govern RCC strength.', 'formula': 'Pu,grav = 1.5(DL + IL) (gravity ULS case)', 'variables': 'DL = dead load (kN)\nIL = imposed load (kN)\nPu,grav = factored gravity column load (kN)', 'reference': 'IS 456:2000 cl. 36.4.1, Table 18; IS 875 series; IS 1893 applicable parts', 'latex': 'P_{u,grav}=1.5(DL+IL)'}, {'section': '3. Loads, dimensions and settlement', 'topic': 'Footing geometry and plan area', 'explanation': 'The footing plan area spreads load over the soil. Projection beyond the column provides a cantilever strip in each direction. In the centered rectangular model the opposite projections are equal.', 'formula': 'A = L B; ax = (L−cx)/2; ay = (B−cy)/2', 'variables': 'A = area (m²)\nL,B = pad length and width (m)\ncx,cy = column dimensions (m)\nax,ay = cantilever projections (m)', 'reference': 'IS 456:2000 cl. 34.2; FOUNDAX geometry', 'latex': 'A=LB,\\qquad a_x=\\frac{L-c_x}{2},\\quad a_y=\\frac{B-c_y}{2}'}, {'section': '3. Loads, dimensions and settlement', 'topic': 'Footing self-weight and gross pressure', 'explanation': 'The gross pressure includes column service load and uniform permanent pressure. The model assumes uniform thickness, concrete unit weight and optional additional permanent pressure. Match SBC definition to gross pressure.', 'formula': 'w = γc D/1000 + w₀; qs = P/A + w', 'variables': 'w = permanent pressure (kPa)\nγc = concrete unit weight (kN/m³)\nD = thickness (mm)\nw₀ = added permanent pressure (kPa)\nP = service load (kN)\nqs = gross average pressure (kPa)', 'reference': 'FOUNDAX uniform-pressure model; IS 456 cl. 34.1', 'latex': 'w=\\gamma_c\\frac{D}{1000}+w_0,\\qquad q_s=\\frac{P}{A}+w'}, {'section': '3. Loads, dimensions and settlement', 'topic': 'Preliminary area and bearing comparison', 'explanation': 'If permanent pressure is below the reported gross allowable pressure, dividing the column force by remaining allowable pressure gives a preliminary area. Adopted L and B are editable; a larger area generally lowers average pressure.', 'formula': 'Areq = P/(SBC − w); qs ≤ SBC', 'variables': 'Areq = required area (m²)\nP = service load (kN)\nSBC = reported gross allowable pressure (kPa)\nw = permanent pressure (kPa)\nqs = gross pressure (kPa)', 'reference': 'FOUNDAX preliminary sizing; IS 456 cl. 34.1; IS 6403', 'latex': 'A_{req}=\\frac{P}{SBC-w},\\qquad q_s\\leq SBC'}, {'section': '3. Loads, dimensions and settlement', 'topic': 'Eccentricity and contact pressure', 'explanation': 'When service moments act at the base, pressure is nonuniform. The formula gives corner extrema only for the linear full-contact trial. A negative qmin signals that this assumption is invalid and a separate analysis is needed.', 'formula': 'qmax/min = qs ± 6|Mx|/(LB²) ± 6|My|/(BL²)', 'variables': 'Mx,My = base service moments (kN·m)\nL,B = plan dimensions (m)\nqs = average gross pressure (kPa)\nqmax,qmin = extreme pressures (kPa)', 'reference': 'Elementary axial + biaxial stress; FHWA spread footing guidance', 'latex': 'q_{\\max,\\min}=q_s\\pm\\frac{6|M_x|}{LB^2}\\pm\\frac{6|M_y|}{BL^2}'}, {'section': '3. Loads, dimensions and settlement', 'topic': 'Immediate, consolidation and secondary settlement', 'explanation': 'Immediate movement is associated with soil deformation. Primary consolidation is time-dependent volume reduction as excess pore pressure dissipates; secondary compression may continue later. Foundax estimates the first two with simplified inputs; no full layered/time analysis.', 'formula': 'St ≈ Si + Sc (model only)', 'variables': 'St = estimated total (mm)\nSi = immediate settlement (mm)\nSc = consolidation settlement (mm)', 'reference': 'IS 8009 (Part 1):1976; FHWA shallow foundations guidance', 'latex': 'S_t\\approx S_i+S_c'}, {'section': '3. Loads, dimensions and settlement', 'topic': 'Elastic settlement', 'explanation': 'Elastic screening uses soil modulus, Poisson ratio and influence factor for idealized uniform pressure. These are not generic constants; obtain compatible values from geotechnical investigation.', 'formula': 'Si = 1000 qnet B (1−ν²) Is / Es', 'variables': 'qnet = simplified net pressure (kPa)\nB = shorter width (m)\nν = Poisson ratio\nIs = influence factor\nEs = soil elastic modulus (kPa)\nSi = settlement (mm)', 'reference': 'FHWA NHI-16-072; simplified elastic estimate', 'latex': 'S_i=1000\\frac{q_{net}B(1-\\nu^2)I_s}{E_s}'}, {'section': '3. Loads, dimensions and settlement', 'topic': 'Consolidation settlement', 'explanation': 'One-layer strain screening uses a representative compressibility and stress increase across a layer. A real settlement estimate may need multiple layers, stress history and time-rate calculation.', 'formula': 'Sc = 1000 mv Δσ′ H; Δσ′ ≈ qnet Iz', 'variables': 'mv = volume compressibility (m²/kN)\nΔσ′ = effective stress increase (kPa)\nH = layer thickness (m)\nIz = average stress influence factor\nSc = settlement (mm)', 'reference': 'IS 8009 (Part 1):1976; simplified linear strain', 'latex': "S_c=1000m_v\\Delta\\sigma'H,\\qquad\\Delta\\sigma'\\approx q_{net}I_z"}, {'section': '3. Loads, dimensions and settlement', 'topic': 'Differential settlement and angular distortion', 'explanation': 'Different movements at neighbouring columns can distort the supported structure. The comparison limit must be selected by the project engineer for the structural system and ground conditions.', 'formula': 'ΔS = |St−Sadj|; θ = ΔS/(1000ℓ)', 'variables': 'St,Sadj = settlements (mm)\nΔS = differential movement (mm)\nℓ = centre distance (m)\nθ = angular distortion (dimensionless)', 'reference': 'IS 1904:2021; FHWA settlement guidance', 'latex': '\\Delta S=|S_t-S_{adj}|,\\qquad\\theta=\\frac{\\Delta S}{1000\\ell}'}, {'section': '4. Reinforced concrete design concepts', 'topic': 'Limit state method (LSM)', 'explanation': 'Limit states address collapse and serviceability. For RCC, factored actions are compared with design resistance; serviceability includes movement, cracking and durability. A single comparison does not certify the whole footing.', 'formula': 'Demand ≤ capacity (for stated limit state)', 'variables': 'ULS = ultimate limit state\nSLS = serviceability limit state', 'reference': 'IS 456:2000 cl. 35–43', 'latex': ''}, {'section': '4. Reinforced concrete design concepts', 'topic': 'Concrete and steel grades', 'explanation': 'M25 denotes a 25 MPa characteristic cube compressive strength at 28 days. Fe415 denotes 415 MPa characteristic yield/proof strength. Higher grade does not automatically make a footing adequate.', 'formula': 'fck = grade strength; fy = yield strength', 'variables': 'fck,fy = characteristic strengths (MPa = N/mm²)', 'reference': 'IS 456:2000 cl. 6, 36', 'latex': ''}, {'section': '4. Reinforced concrete design concepts', 'topic': 'Effective depth and clear cover', 'explanation': 'Effective depth is measured from the compression face to the centroid of tension steel. The bottom X bars and upper Y bars have different depths because bar layers overlap.', 'formula': 'dx = D−C−φx/2; dy = D−C−φx−φy/2', 'variables': 'D = thickness (mm)\nC = bottom clear cover (mm)\nφx,φy = diameters (mm)\ndx,dy = effective depths (mm)', 'reference': 'IS 456:2000 cl. 26.4, 34.1; FOUNDAX layer model', 'latex': 'd_x=D-C-\\frac{\\phi_x}{2},\\qquad d_y=D-C-\\phi_x-\\frac{\\phi_y}{2}'}, {'section': '4. Reinforced concrete design concepts', 'topic': 'Net factored structural pressure', 'explanation': 'For the idealized centered pad, uniform permanent pressure cancels with the corresponding downward loads for cantilever structural demand. A real load analysis must treat nonuniform weight, surcharge and combinations consistently.', 'formula': 'qu = γF P/A', 'variables': 'qu = idealized net factored pressure (kPa)\nγF = assumed load multiplier\nP = service column load (kN)\nA = plan area (m²)', 'reference': 'FOUNDAX simplification; IS 456 Table 18', 'latex': 'q_u=\\frac{\\gamma_F P}{A}'}, {'section': '4. Reinforced concrete design concepts', 'topic': 'Bending moment', 'explanation': "Upward soil pressure bends the pad projecting from the column; bottom steel normally resists tension. For the simplified rectangular stress distribution, a unit-width cantilever's face moment is calculated in both directions.", 'formula': 'Mu = qu a²/2', 'variables': 'Mu = moment per metre (kN·m/m)\nqu = net pressure (kPa)\na = column-face projection (m)', 'reference': 'IS 456:2000 cl. 34.2.3; uniform cantilever', 'latex': 'M_u=\\frac{q_ua^2}{2}'}, {'section': '4. Reinforced concrete design concepts', 'topic': 'Neutral axis and flexural resistance', 'explanation': 'The neutral axis separates compression and tension. In the simplified singly reinforced rectangular section, tension and compression forces balance. Moment resistance is checked only if the neutral-axis limit is satisfied.', 'formula': 'xu = 0.87fy Ast/(0.36fck b); MR = 0.87fy Ast(d−0.42xu)/10⁶', 'variables': 'xu = neutral-axis depth (mm)\nfy,fck = strength (MPa)\nAst = steel area (mm²)\nb = strip width (1000 mm)\nd = effective depth (mm)\nMR = moment resistance (kN·m per strip)', 'reference': 'IS 456:2000 cl. 38; simplified singly reinforced model', 'latex': 'x_u=\\frac{0.87f_yA_{st}}{0.36f_{ck}b},\\quad M_R=\\frac{0.87f_yA_{st}(d-0.42x_u)}{10^6}'}, {'section': '4. Reinforced concrete design concepts', 'topic': 'One-way shear', 'explanation': 'A crack across the footing strip is a beam-type shear mechanism. For a footing on soil the simplified critical section lies at effective depth from the column face. Check nominal shear stress against concrete shear resistance.', 'formula': 'Vu = qu max(a−d/1000,0); τv = Vu/d (1 m strip)', 'variables': 'Vu = force per metre (kN/m)\nqu = pressure (kPa)\na = projection (m)\nd = effective depth (mm)\nτv = nominal stress (MPa)', 'reference': 'IS 456:2000 cl. 34.2.4, 40.1', 'latex': 'V_u=q_u\\max(a-d/1000,0),\\qquad\\tau_v=V_u/d'}, {'section': '4. Reinforced concrete design concepts', 'topic': 'Table 19 and Table 20', 'explanation': 'Table 19 relates design concrete shear strength to concrete grade and tensile steel percentage. FOUNDAX interpolates its selected grade values with conservative slab factor k=1. Table 20 is used for a separate maximum slab shear screen.', 'formula': 'pt = 100 Ast/(b d); τv ≤ τc', 'variables': 'pt = tensile steel percentage (%)\nAst = area (mm² per strip)\nb,d = width and depth (mm)\nτv,τc = shear stresses (MPa)', 'reference': 'IS 456:2000 cl. 40.2, Tables 19–20; Reference Tables', 'latex': 'p_t=\\frac{100 A_{st}}{bd},\\qquad\\tau_v\\leq\\tau_c'}, {'section': '4. Reinforced concrete design concepts', 'topic': 'Two-way or punching shear', 'explanation': 'A concentrated column force can cause failure around the loaded area. The centered screening perimeter lies d/2 away from the column faces. The workbook uses the smaller effective depth and net force outside that area; nonuniform moment transfer needs separate checks.', 'formula': 'b₀=2(cx+cy+2dp); Vp=qu[A−(cx+dp)(cy+dp)]; τp=Vp/(1000 b₀ dp)', 'variables': 'cx,cy = column sizes (m)\ndp = smaller effective depth (m)\nb₀ = critical perimeter (m)\nA = pad area (m²)\nVp = shear force (kN)\nτp = punching stress (MPa)', 'reference': 'IS 456:2000 cl. 31.6, 34.2.4', 'latex': 'b_0=2(c_x+c_y+2d_p),\\quad V_p=q_u[A-(c_x+d_p)(c_y+d_p)],\\quad\\tau_p=\\frac{V_p}{1000b_0d_p}'}, {'section': '4. Reinforced concrete design concepts', 'topic': 'Punching shear limit', 'explanation': 'For the simplified case without punching shear reinforcement, the nominal comparison depends on the column aspect ratio and concrete grade. Other provisions, geometry and eccentric effects may govern.', 'formula': 'τp,lim = min(1, 0.5+βc) × 0.25√fck', 'variables': 'βc = shorter/longer column side\nfck = strength (MPa)\nτp,lim = comparison limit (MPa)', 'reference': 'IS 456:2000 cl. 31.6.3.1', 'latex': '\\tau_{p,lim}=\\min(1,0.5+\\beta_c)\\,0.25\\sqrt{f_{ck}}'}, {'section': '5. Reinforcement, load transfer and durability', 'topic': 'Steel area, diameter and spacing', 'explanation': 'X bars run in the length direction, spaced across the width. Y bars run in the width direction, spaced across the length. The provided area per metre increases with diameter and decreases with spacing.', 'formula': 'Ast = (πφ²/4)(1000/s)', 'variables': 'Ast = area per metre (mm²/m)\nφ = bar diameter (mm)\ns = centre-to-centre spacing (mm)', 'reference': 'IS 456:2000 cl. 26, 34.3', 'latex': 'A_{st}=\\frac{\\pi\\phi^2}{4}\\frac{1000}{s}'}, {'section': '5. Reinforcement, load transfer and durability', 'topic': 'Minimum steel and spacing', 'explanation': 'The workbook screens HYSD slab minimum steel and main bar spacing. Minimum steel does not replace strength requirements or a detailed drawing. Clear spacing, aggregate size, crack control and other applicable limits still matter.', 'formula': 'As,min = 0.0012 bD; smax = min(3d,300 mm)', 'variables': 'b = strip width (1000 mm)\nD,d = total and effective depth (mm)\nAs,min = minimum area (mm²)\nsmax = spacing screen (mm)', 'reference': 'IS 456:2000 cl. 26.3, 26.5.2.1, 34.5', 'latex': 'A_{s,min}=0.0012bD,\\qquad s_{max}=\\min(3d,300\\text{ mm})'}, {'section': '5. Reinforcement, load transfer and durability', 'topic': 'Rectangular reinforcement distribution', 'explanation': 'Long-direction tensile steel is distributed across the resisting width. Short-direction tensile steel has a central band of width equal to the shorter footing side; the remainder is distributed outside the band. Actual bar count, area and layout must be verified.', 'formula': 'Central band fraction = 2/(β+1)', 'variables': 'β = longer/shorter pad dimension\nFraction refers to total short-direction steel area', 'reference': 'IS 456:2000 cl. 34.3.1', 'latex': '\\text{Central fraction}=\\frac{2}{\\beta+1}'}, {'section': '5. Reinforcement, load transfer and durability', 'topic': 'Development length and anchorage', 'explanation': 'Bond transfers bar force to the concrete. Development length is the required embedded length for the assumed steel stress. The workbook screens straight tension anchorage of deformed bars; hooks, bends, curtailment and other cases require detailing.', 'formula': 'Ld = φσs/(4τbd); σs = 0.87fy in model', 'variables': 'Ld = development length (mm)\nφ = bar diameter (mm)\nσs = design bar stress (MPa)\nτbd = design bond stress (MPa)', 'reference': 'IS 456:2000 cl. 26.2.1–26.2.3, 34.2.4.3', 'latex': 'L_d=\\frac{\\phi\\sigma_s}{4\\tau_{bd}},\\qquad\\sigma_s=0.87 f_y\\;(\\text{model})'}, {'section': '5. Reinforcement, load transfer and durability', 'topic': 'Column-to-footing bearing and load transfer', 'explanation': 'Load moves from the column into the footing through concrete contact and, where needed, steel. The workbook uses an unenhanced concrete bearing comparison for concentric loading; enhanced bearing and moment transfer need independent proof.', 'formula': 'σc = Pu/Ac; σlim = 0.45 min(fck,fck,c) (no enhancement)', 'variables': 'Pu = factored load (N)\nAc = contact area (mm²)\nσc,σlim = contact stress/limit (MPa)\nfck,fck,c = footing/column strengths (MPa)', 'reference': 'IS 456:2000 cl. 34.4.1–34.4.2; conservative screen', 'latex': '\\sigma_c=\\frac{P_u}{A_c},\\qquad\\sigma_{lim}=0.45\\min(f_{ck},f_{ck,c})'}, {'section': '5. Reinforcement, load transfer and durability', 'topic': 'Dowels and extended column bars', 'explanation': 'Bars across the joint help transfer forces and maintain continuity. Minimum area, count, diameter and embedment can be screened, but joint capacity, actual extensions and development must be verified.', 'formula': 'Ad = nπφd²/4; Ad,min = 0.005 Ac', 'variables': 'Ad = provided dowel area (mm²)\nn = bar count\nφd = bar diameter (mm)\nAc = supported column area (mm²)', 'reference': 'IS 456:2000 cl. 34.4.3; minimum four bars, diameter provision', 'latex': 'A_d=n\\frac{\\pi\\phi_d^2}{4},\\qquad A_{d,min}=0.005A_c'}, {'section': '5. Reinforcement, load transfer and durability', 'topic': 'Cover, exposure and durability', 'explanation': 'Cover reduces corrosion risk and improves fire and durability performance. Exposure class also influences concrete grade, water-cement ratio and cement content. Footing bottom cover screen uses the 50 mm minimum and other applicable cover constraints; verify actual soil chemistry and detailing.', 'formula': 'Cmin = max(50 mm, exposure cover, bar diameter) (model)', 'variables': 'Cmin = screened minimum cover (mm)\nExposure = environmental classification; Table 5 and Table 16', 'reference': 'IS 456:2000 cl. 26.4, Tables 5 & 16', 'latex': 'C_{min}=\\max(50\\text{ mm},C_{exposure},\\phi)'}, {'section': '5. Reinforcement, load transfer and durability', 'topic': 'Stability: sliding, overturning and uplift', 'explanation': 'Horizontal forces, eccentric loading and groundwater can cause sliding, overturning or uplift. These are distinct checks requiring the full force and moment set, resistance, soil/contact conditions and load combinations. FOUNDAX does not certify them.', 'formula': '—', 'variables': '—', 'reference': 'IS 1904:2021; independent stability analysis', 'latex': ''}, {'section': '6. Construction, verification and viva', 'topic': 'Design workflow and required data', 'explanation': 'Establish load cases, column geometry, soil report, groundwater, grades and exposure. Compare preliminary geometry and geotechnical limits; assess RCC actions and resistance; evaluate settlement and stability; verify drawings and detailing. FOUNDAX is for academic screening and review.', 'formula': '—', 'variables': '—', 'reference': 'IS 1904:2021; IS 456:2000 cl. 34; IS 6403:1981', 'latex': ''}, {'section': '6. Construction, verification and viva', 'topic': 'Construction sequence and quality checks', 'explanation': 'Conceptual sequence: set out, inspect founding strata, review preparation/blinding, check reinforcement and cover against approved drawings, inspect concrete placement and curing, then inspect backfill. Site work belongs to qualified professionals.', 'formula': '—', 'variables': '—', 'reference': 'IS 1904:2021; IS 456:2000 cl. 13, 15–17', 'latex': ''}, {'section': '6. Construction, verification and viva', 'topic': 'Viva: why rectangular footing?', 'explanation': 'A rectangular plan helps match unequal column dimensions, space restrictions or layout. It allows independent L and B selection, but steel distribution and loading assumptions must also be checked.', 'formula': '—', 'variables': '—', 'reference': 'IS 456:2000 cl. 34.3.1', 'latex': ''}, {'section': '6. Construction, verification and viva', 'topic': 'Viva: bearing vs punching shear?', 'explanation': 'Bearing pressure is stress transferred to soil; soil bearing failure concerns the ground. RCC punching is a concrete two-way shear mechanism around the loaded column. Passing one check does not guarantee the other.', 'formula': '—', 'variables': '—', 'reference': 'IS 6403:1981; IS 456:2000 cl. 31.6, 34', 'latex': ''}, {'section': '6. Construction, verification and viva', 'topic': 'Viva: why service load and factored load differ?', 'explanation': 'Service loading represents expected use and is used for the allowable soil pressure comparison and settlement screening. Factored load combinations are used for ultimate limit-state resistance; the actual governing combination must be established.', 'formula': '—', 'variables': '—', 'reference': 'IS 456:2000 cl. 35–36, Table 18', 'latex': ''}, {'section': '6. Construction, verification and viva', 'topic': 'Viva: why can a check show REVIEW?', 'explanation': 'A missing measured parameter, incomplete geometry, moment, load combination or drawing prevents the relevant comparison. WITHIN LIMIT means just the displayed assumed comparison, not a declaration of safety. Review the actual data and scope.', 'formula': '—', 'variables': 'REVIEW = missing input or separate verification required', 'reference': 'FOUNDAX status logic', 'latex': ''}, {'section': '6. Construction, verification and viva', 'topic': 'Viva: why reinforcement near footing bottom?', 'explanation': 'For the centered, uniform upward soil-pressure cantilever idealization, the footing projection develops bottom tension near the column face. Actual tension distribution depends on load cases and geometry.', 'formula': '—', 'variables': '—', 'reference': 'IS 456:2000 cl. 34.2.3, 34.3', 'latex': ''}, {'section': '6. Construction, verification and viva', 'topic': 'Units and conversion', 'explanation': 'Use internally consistent units. A force divided by area gives pressure. In the unit-width RCC strip the formulas explicitly account for conversion from kN to N and from metres to millimetres.', 'formula': '1 kPa = 1 kN/m²; 1 MPa = 1 N/mm²; 1 m = 1000 mm', 'variables': 'Use exact conversions when moving from geotechnical to RCC calculations.', 'reference': 'SI units; FOUNDAX unit conventions', 'latex': ''}]
_THEORY_SOURCES = [['IS 456:2000', 'Plain and reinforced concrete; cl. 26, 31.6, 34, 36, 38, 40 and tables referenced. Verify applicable amendments.', 'https://law.resource.org/pub/in/bis/S03/is.456.2000.pdf'], ['IS 6403:1981', 'Shallow foundation bearing capacity methods; general shear clauses and correction factors.', 'https://law.resource.org/pub/in/bis/S03/is.6403.1981.pdf'], ['BIS soil mechanics reference collection', 'IS 1904:2021, IS 1892:2021, IS 8009 (Part 1):1976: verify current edition, provisions and applicability.', 'https://www.bis.gov.in/wp-content/uploads/2025/03/news_2024-09-09_11.pdf'], ['FHWA Geotechnical Technical Guidance Manual', 'Shallow foundations and process guidance (section 4.3.1).', 'https://highways.fhwa.dot.gov/sites/fhwa.dot.gov/files/geotechnical-tgm.pdf'], ['FHWA NHI-16-072', 'Geotechnical reference for foundation settlements. Simplified academic formulas do not replace actual site study.', 'https://www.fhwa.dot.gov/engineering/geotech/pubs/nhi16072.pdf']]

def show_footing_theory():
    with st.expander("Shallow Foundation & Isolated Footing — Theory", expanded=False):
        st.caption("Academic notes: 48 topics, including core formulas, variables, units, code references and viva questions. This does not authorize construction.")
        sections = list(dict.fromkeys(item["section"] for item in _THEORY_TOPICS))
        choice = st.selectbox("Choose theory section", sections + ["All topics"], key="foundax_isolated_theory_chapter")
        for item in _THEORY_TOPICS:
            if choice != "All topics" and item["section"] != choice:
                continue
            st.markdown("#### " + item["topic"])
            st.write(item["explanation"])
            if item["formula"] != "—":
                if item["latex"]:
                    st.latex(item["latex"])
                else:
                    st.write("Formula / concept: " + item["formula"])
            if item["variables"] != "—":
                st.markdown("**Variables / units**")
                for line in item["variables"].splitlines():
                    st.write(line)
            st.caption("Reference: " + item["reference"])
            st.divider()
        st.markdown("**Source reading**")
        for name, desc, url in _THEORY_SOURCES:
            st.markdown(f"- [{name}]({url}) — {desc}")

st.title("Isolated Footing Analysis")
with st.expander("Formula symbols, variables, units & IS Code context"):
    st.write("P: service column load (kN); SBC: gross allowable bearing pressure (kN/m²); L, B: footing dimensions (m); cx, cy: column dimensions (m); D: thickness (mm); dx, dy: effective depths (mm); Ast: steel area per metre width (mm²/m).")
    st.write("IS 456:2000: Clause 34 (footings), 26 (detailing), 38 (flexure), 40 (shear), 31.6 (punching). Exact applicability requires independent review.")
st.write("Preliminary analysis of a centrally loaded rectangular isolated footing.")
st.caption("Educational calculation module | Not a construction-ready structural design")
show_footing_theory()
st.divider()
st.header("1. Input Parameters")
with st.form("isolated_footing_analysis_form"):
    c1,c2=st.columns(2)
    with c1:
        P=st.number_input("Column Service Load, P (kN)",1.0,value=1000.0,help='Load transferred by the column before applying a load factor.')
        st.caption('Load transferred by the column before applying a load factor.')
        sbc=st.number_input("Gross allowable SBC (kN/m²)",1.0,value=200.0,help='Maximum gross pressure allowed by the soil investigation.')
        st.caption('Maximum gross pressure allowed by the soil investigation.')
        cx=st.number_input("Column length X (m)",0.1,value=0.4,help='Column dimension parallel to footing length.')
        st.caption('Column dimension parallel to footing length.')
        cy=st.number_input("Column breadth Y (m)",0.1,value=0.4,help='Column dimension parallel to footing breadth.')
        st.caption('Column dimension parallel to footing breadth.')
        L=st.number_input("Footing length L (m)",0.2,value=2.8,help='Total footing length in X direction.')
        st.caption('Total footing length in X direction.')
        B=st.number_input("Footing breadth B (m)",0.2,value=2.2,help='Total footing width in Y direction.')
        st.caption('Total footing width in Y direction.')
        D=st.number_input("Overall thickness D (mm)",100.0,value=500.0,help='Total concrete thickness from top to bottom.')
        st.caption('Total concrete thickness from top to bottom.')
        density=st.number_input("Concrete unit weight (kN/m³)",1.0,value=25.0,help="Weight of one cubic metre of concrete.")
        st.caption('Weight of one cubic metre of concrete.')
        extra=st.number_input("Uniform additional permanent pressure (kN/m²)",0.0,value=0.0,help='Additional uniform permanent load per square metre, excluding footing concrete.')
        st.caption('Additional uniform permanent load per square metre, excluding footing concrete.')
    with c2:
        fck=st.selectbox("Concrete grade (MPa)",[20,25,30,35,40],index=1,help='Characteristic concrete compressive strength; 25 means M25.')
        st.caption('Characteristic concrete compressive strength; 25 means M25.')
        fy=st.selectbox("Steel grade (MPa)",[415,500],help='Characteristic steel yield strength; 415 means Fe415.')
        st.caption('Characteristic steel yield strength; 415 means Fe415.')
        cover=st.number_input("Clear cover (mm)",20.0,value=50.0,help='Clear distance from bottom concrete surface to nearest steel surface.')
        st.caption('Clear distance from bottom concrete surface to nearest steel surface.')
        px=st.number_input("Bottom X bar diameter (mm)",8.0,value=12.0,help='Diameter of bars running along length, in the lowest layer.')
        st.caption('Diameter of bars running along length, in the lowest layer.')
        py=st.number_input("Upper Y bar diameter (mm)",8.0,value=12.0,help='Diameter of bars running along breadth, above X bars.')
        st.caption('Diameter of bars running along breadth, above X bars.')
        sx=st.number_input("X bar spacing (mm)",20.0,value=150.0,help='Centre-to-centre gap between bars running along X, measured across Y. 150 mm means 15 cm.')
        st.caption('Centre-to-centre gap between bars running along X, measured across Y. 150 mm means 15 cm.')
        sy=st.number_input("Y bar spacing (mm)",20.0,value=150.0,help='Centre-to-centre gap between bars running along Y, measured across X.')
        st.caption('Centre-to-centre gap between bars running along Y, measured across X.')
        gamma=st.number_input("Assumed load multiplier",1.0,value=1.5,help='Illustrative factor multiplying service column load.')
        st.caption('Illustrative factor multiplying service column load.')
    calculate=st.form_submit_button("Calculate Preliminary Footing Analysis")
if calculate:
    st.session_state["isolated_rect_calculated"] = True
if st.session_state.get("isolated_rect_calculated", False):
    dx=D-cover-px/2
    dy=D-cover-px-py/2
    if min(dx,dy)<=0 or L<=cx or B<=cy or sx<=px or sy<=py:
        st.error("Invalid geometry or reinforcement inputs."); st.stop()
    A=L*B
    w=density*D/1000+extra
    qs=P/A+w
    qu=gamma*P/A
    required=P/(sbc-w) if sbc>w else None
    ax=(L-cx)/2; ay=(B-cy)/2
    st.header("2. Preliminary Sizing Results")
    r1,r2,r3=st.columns(3)
    r1.metric("Required Plan Area",f"{required:.3f} m²" if required else "Not feasible")
    r2.metric("Adopted Footing Dimensions",f"{L:.2f} × {B:.2f} m")
    r3.metric("Provided Plan Area",f"{A:.3f} m²")
    st.subheader("2.1 Geometry Summary")
    geometry=pd.DataFrame([("Footing length (m)",L),("Footing breadth (m)",B),("Column X (m)",cx),("Column Y (m)",cy),("Thickness (mm)",D),("Effective depth X (mm)",dx),("Effective depth Y (mm)",dy),("Projection X (m)",ax),("Projection Y (m)",ay)],columns=["Parameter","Value"])
    st.dataframe(geometry,hide_index=True)
    st.header("3. Engineering Formulas and Calculations")
    calculations=[]
    explanations={"Required Footing Area":"Minimum soil contact area estimated from the load and remaining allowable soil pressure.","Rectangular Footing Area":"Length multiplied by width gives the actual contact area.","Average Service Bearing Pressure":"Average pressure on soil including permanent loads; compare with SBC.","Net Factored Pressure":"Idealized upward pressure used for structural demand after uniform permanent loads cancel.","Projection":"Distance from column face to footing edge in the named direction.","Effective depth":"Distance from top compression face to centre of tension steel.","Bending Moment Demand":"Bending action caused by upward soil pressure on the projecting strip.","One-Way Shear Demand":"Shear force across a strip at effective depth from the column face.","Provided reinforcement":"Steel cross-sectional area in a one metre wide strip.","Flexural capacity":"Estimated bending resistance of the singly reinforced strip.","Critical perimeter":"Length of the assumed punching control boundary around the column.","Punching force":"Net upward force outside the control perimeter."}


    symbol_groups = {
        "Required Footing Area": "A_req: required area (m²); P: service column load (kN); SBC: allowable gross soil pressure (kN/m²); w: uniform permanent pressure (kN/m²).",
        "Rectangular Footing Area": "A: provided area (m²); L: footing length (m); B: footing breadth (m).",
        "Average Service Bearing Pressure": "q_s: gross service pressure (kN/m²); P: service column load (kN); A: footing area (m²); w: permanent pressure (kN/m²).",
        "Net Factored Pressure": "q_u: net factored soil pressure (kN/m²); γ: assumed load multiplier (dimensionless); P: service column load (kN); A: footing area (m²).",
        "Projection": "a: projection beyond column face (m); l: footing dimension in the named direction (m); c: column dimension in that direction (m); 2: two equal projections.",
        "Effective depth X": "d_x: X effective depth (mm); D: total thickness (mm); C: clear cover (mm); φ_x: X bar diameter (mm); 2: converts diameter to radius.",
        "Effective depth Y": "d_y: Y effective depth (mm); D: total thickness (mm); C: clear cover (mm); φ_x: lower X bar diameter (mm); φ_y: upper Y bar diameter (mm); 2: converts diameter to radius.",
        "Bending Moment Demand": "M_u: bending moment per metre width (kN·m/m); q_u: net factored pressure (kN/m²); a: projection (m); 2: uniform-load cantilever coefficient.",
        "One-Way Shear Demand": "V_u: shear force per metre width (kN/m); q_u: net factored pressure (kN/m²); a: projection (m); d: effective depth (mm); 1000: mm per metre; max: selects the larger value, preventing negative shear length.",
        "Provided reinforcement": "A_st: provided steel area per metre width (mm²/m); π: 3.14159; φ: bar diameter (mm); s: centre-to-centre spacing (mm); 1000: strip width (mm); 4: circular area coefficient.",
        "Flexural capacity": "M_R: estimated moment resistance (kN·m/m); f_y: steel yield strength (MPa); A_st: provided steel (mm²/m); d: effective depth (mm); x_u: neutral axis depth (mm); 0.87 and 0.42: stress-block coefficients; 10^6: N·mm to kN·m conversion.",
        "Critical perimeter": "b_0: punching control perimeter (m); c_x and c_y: column dimensions (m); d: smaller effective depth converted to metres; 2: rectangular perimeter coefficient.",
        "Punching force": "V_p: punching force (kN); q_u: net factored pressure (kN/m²); L and B: footing dimensions (m); c_x and c_y: column dimensions (m); d: smaller effective depth (m)."
    }

    heading_number = [0]

    def numbered_heading(title):
        heading_number[0] += 1
        clean_title = re.sub(r"^3\.\d+\s+", "", title)
        st.subheader(f"3.{heading_number[0]} {clean_title}")

    def formula(title,eq,sub,value,unit):
        numbered_heading(title)
        meaning=next((v for k,v in explanations.items() if k in title), "Intermediate calculation for the academic model.")
        st.write("Purpose: " + meaning)
        st.caption("Formula")
        st.latex(eq)
        st.markdown("**Where (symbols and units):**")
        symbols = next((v for k,v in symbol_groups.items() if k in title), "See formula reference guide.")
        for item in symbols.split("; "):
            symbol, sep, meaning_text = item.partition(": ")
            if sep:
                display_symbol = symbol.replace(" and ", r"\;\mathrm{and}\;").replace("γ", r"\gamma").replace("φ", r"\phi").replace("π", r"\pi")
                import re as symbol_re
                display_symbol = symbol_re.sub(r"_([a-zA-Z0-9]+)", r"_{\1}", display_symbol)
                st.markdown(f"${display_symbol}$ = {meaning_text.rstrip('.')}")
            else:
                st.write(item)
        st.caption("Substitution of entered or previously calculated values")
        st.latex(sub)
        st.write(f"Result: {value:.3f} {unit}")
        calculations.append([title,eq,sub,value,unit,meaning])
    if required is not None:
        formula("3.1 Required Footing Area",r"A_{req}=P/(SBC-w)",rf"{P}/({sbc}-{w:.3f})",required,"m²")
    else: st.error("Permanent pressure alone reaches or exceeds SBC.")
    formula("3.2 Rectangular Footing Area",r"A=LB",rf"{L}\times {B}",A,"m²")
    formula("3.3 Average Service Bearing Pressure",r"q_s=P/A+w",rf"{P}/{A:.3f}+{w:.3f}",qs,"kN/m²")
    formula("3.4 Net Factored Pressure",r"q_u=\gamma P/A",rf"{gamma}\times {P}/{A:.3f}",qu,"kN/m²")
    st.write("Uniform permanent pressure is included in gross bearing and assumed to cancel in net structural demand. Load multiplier is illustrative.")
    rows=[]
    def check(name,v,lim,unit,ref,minimum=False):
        status="REVIEW REQUIRED" if v is None or lim is None else ("PASS" if (v>=lim if minimum else v<=lim) else "FAIL")
        rows.append([name,v,lim,unit,ref,status])
    check("Gross bearing",qs,sbc,"kN/m²","Geotechnical SBC")
    for axis,a,d,phi,spacing,t,dim,col in [("X",ax,dx,px,sx,None,L,cx),("Y",ay,dy,py,sy,None,B,cy)]:
        formula(f"3.5 Projection {axis}",r"a=(l-c)/2",rf"({dim}-{col})/2",a,"m")
        sub=rf"{D}-{cover}-{px}/2" if axis=="X" else rf"{D}-{cover}-{px}-{py}/2"
        formula(f"Effective depth {axis}",r"d_x=D-C-\phi_x/2" if axis=="X" else r"d_y=D-C-\phi_x-\phi_y/2",sub,d,"mm")
        M=qu*a*a/2; V=qu*max(a-d/1000,0); ast=math.pi*phi**2/4*1000/spacing
        formula(f"3.6 Bending Moment Demand {axis}",r"M_u=q_u a^2/2",rf"{qu:.3f}\times {a:.3f}^2/2",M,"kN·m/m")
        formula(f"3.7 One-Way Shear Demand {axis}",r"V_u=q_u\max(a-d/1000,0)",rf"{qu:.3f}\times {max(a-d/1000,0):.3f}",V,"kN/m")
        formula(f"Provided reinforcement {axis}",r"A_{st}=\pi\phi^2(1000)/(4s)",rf"\pi {phi}^2(1000)/(4\times {spacing})",ast,"mm²/m")
        xu=0.87*fy*ast/(0.36*fck*1000)
        cap=0.87*fy*ast*(d-0.42*xu)/1e6 if xu/d<=(0.48 if fy==415 else 0.46) else None
        if cap is not None: formula(f"Flexural capacity {axis}",r"M_R=0.87f_y A_{st}(d-0.42x_u)/10^6",rf"0.87\times {fy}\times {ast:.2f}({d:.2f}-0.42\times {xu:.2f})/10^6",cap,"kN·m/m")
        check(f"Bending {axis}",M,cap,"kN·m/m","IS 456 cl. 38; simplified singly reinforced strip")
        st.write(f"Steel percentage {axis}: {100*ast/(1000*d):.3f}%")
        t = table19_strength(fck, 100*ast/(1000*d))
        check(f"One-way shear stress {axis}",V/d,t,"MPa","IS 456 Table 19; interpolated; k=1")
        check(f"Maximum slab shear {axis}",V/d,0.5*_TABLE20[[20,25,30,35,40].index(fck)],"MPa","IS 456 cl. 40.2.3.1; Table 20")
        check(f"Minimum steel {axis}",ast,0.0012*1000*D,"mm²/m","Slab minimum HYSD; detailing review",True)
        check(f"Bar spacing {axis}",spacing,min(3*d,300),"mm","Slab main steel spacing screening")
    dp=min(dx,dy)/1000; u=2*(cx+cy+2*dp)
    numbered_heading("Simplified Punching Shear Demand")
    if cx+dp<L and cy+dp<B:
        Vp=qu*(A-(cx+dp)*(cy+dp)); stress=Vp/(u*dp*1000)
        formula("Critical perimeter",r"b_0=2(c_x+c_y+2d)",rf"2({cx}+{cy}+2\times {dp:.3f})",u,"m")
        formula("Punching force",r"V_p=q_u[LB-(c_x+d)(c_y+d)]",rf"{qu:.3f}[{A:.3f}-({cx}+{dp:.3f})({cy}+{dp:.3f})]",Vp,"kN")
        check("Punching shear stress",stress,min(1,0.5+min(cx,cy)/max(cx,cy))*0.25*math.sqrt(fck),"MPa","IS 456 cl. 31.6; concentric screening")
    else: check("Punching shear",None,None,"MPa","Perimeter does not fit")
    check("Cover",cover,50,"mm","Footing minimum; exposure review",True)
    for name in ["Development length and anchorage","Settlement","Column-footing load transfer","Complete detailing and load combinations"]: check(name,None,None,"—","Independent review required")
    st.header("4. Structural Demand and Capacity Summary")
    st.caption("PASS means only this individual comparison meets the assumed limit. FAIL means it does not. REVIEW means more information or independent verification is required.")
    summary=pd.DataFrame(rows,columns=["Parameter","Calculated Value","Limiting Value","Unit","Reference","Status"])
    st.dataframe(summary,hide_index=True)
    with st.expander("IS Code Reference Tables"):
        st.write("IS 456:2000, Table 19 (printed page 73): concrete shear strength based on concrete grade and tensile steel percentage. Linear interpolation is used between tabulated percentages with conservative slab factor k=1.")
        st.dataframe(pd.DataFrame(_TABLE19, columns=["Steel %", "M20", "M25", "M30", "M35", "M40"]), hide_index=True)
        st.write("Table 20 (printed page 73): maximum shear stress (MPa).")
        st.dataframe(pd.DataFrame([_TABLE20], columns=["M20", "M25", "M30", "M35", "M40"]), hide_index=True)
        st.caption("The Excel Reference Tables sheet also lists the bond, exposure and soil-bearing data. The Theory sheet contains the study guide.")
    st.header("5. Engineering Interpretation")
    st.write(f"Adopted rectangular footing: {L:.2f} × {B:.2f} m. Gross service pressure: {qs:.3f} kN/m² against {sbc:.3f} kN/m².")
    st.write("Individual checks are screening results only. Pending checks prevent any overall safety conclusion.")
    st.subheader("Dynamic Excel calculation workbook")
    st.caption("The workbook has the same four sheets as the standalone theory workbook. Edit yellow cells in Excel to recalculate results, numerical limits, and statuses.")
    use_example_data = st.checkbox("Include illustrative soil and durability data (academic example only)", value=False)
    st.caption("By default, unentered soil, settlement and detailing data are blank and their checks show REVIEW. The example option is not real building data.")
    excel_bytes = build_dynamic_footing_excel(
        dict(P=P,SBC=sbc,L=L,B=B,cx=cx,cy=cy,D=D,density=density,extra=extra,
             fck=fck,fy=fy,cover=cover,px=px,py=py,sx=sx,sy=sy,gamma=gamma),
        use_example_data=use_example_data,
    )
    st.download_button("Download Excel Report (.xlsx)", excel_bytes,
                       "FOUNDAX_AI_Dynamic_Isolated_Footing_Theory.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    # ======================================
    # 9. LIMITATIONS
    # ======================================

    st.header("6. Assumptions and Limitations")

    st.warning(
        "The analysis assumes a centrally loaded "
        "rectangular footing and uniform soil pressure. "
        "It omits complete treatment of footing "
        "nonuniform soil overburden, load eccentricity, "
         "complete settlement and load combinations, detailed reinforcement, structural "
        "independent capacity checks and code validation. "
        "This is not a verified IS 456 design and must "
        "not be used for construction."
    )

else:
    st.info(
        "Enter the input parameters and click "
        "'Calculate Preliminary Footing Analysis' "
        "to display the calculation report."
    )

