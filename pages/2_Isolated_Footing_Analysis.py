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
    '4x1yjaekPVLaJ6UDUjokpaNNKdESvTXeIdd4StojpX1SOiClQ1I62pQSLdFb4x1yjaekPVLaJ6UDUjokpaNNKdESvTXeIdd4Stoj'
    'pX1SOiClQ1I62pTebYmrt8a75BpPSXuktE9KB6R0SEpHm9KmJexvdiBLyn5cxjztPD5LjpNyOedBdz7Pf8NfeeNtqX5t2sZKyhcp'
    'O9CJk/HBTsbO58U4nidN2Zf54pUo91f/H1BLAwQUAAAACACzm5BdIWQMy+oOAAC3VQAAGAAAAHhsL3dvcmtzaGVldHMvc2hlZXQz'
    'LnhtbKVc247jxhH9lYaCALvADMVr67IeG2uJpBfwGguPL88csqVhTJEKSc0lT/4HB8hvJMgfOO/5CH9JuilpRIqnqJ6NscaMDk+T'
    'XYfFYlV1j7746mmTsQdRVmmR34wswxwxkcdFkubrm9GuXl1PR199+cXT/LEof6nuhaiZHJBX86eb0X1db+fjcRXfi01UGcVW5PLY'
    'qig3US0/lutxtS1FlDTDNtnYNk0+3kRpPlInbNBPpfq1ju4WRVaUrFzf3YyCYOa///prd8TG6uA2WotbUf+4/VSyVVr/UHySgJxp'
    'c3jcOU/z60+peKw6n1h1XzyGZZp8m+aiuhlJE5U1d0Xxizr8IVHQ/lK5YM+32yytb0Z8xOpi+61Y1QuRZTej95MRi+I6fRCfJO1m'
    'dFfUdbFRx0esqqNaQquy+JvIOxNTF+h+Os0taJSSZiViFe2y+vvi8RuRru/lxS3vYH1cZNXhJ9ukeWP3Jnpqfj6mSX1/M7KNqT1T'
    '/9nOxOSm58qJ3qdJIvLG1HhXyXn+vOdap9PuT2cfTme/nM6avmK4cxjufN5w9zDc/bzh3mG493nD+WE4/7zhk8PwySuGj093tHGB'
    'ZVRH6kNZPLKyITV33z0OfvGHxj9jxXkvSVVzw8Yv2NcAWwBsCTAfYAHAwjY2bqbcmrm9n7ntDM3cBjPfY9Jgya3qsmE/fOnna/ms'
    'ilJGIVaKlShlTBIskWqpSz/shTyZuj+J1zEVYD7AAoCFbaxnqqNzkxxg6h7jZ6Z+/2LeD9FdJipoIDjdEmA+wAKAhc7QvXR1DHSB'
    'gQBbAGwJMB9gAcBCd2jm3mHms6GZe2Dme8wyz+7Nh1vmenwuX1wm++PXv+/vELNm7E0lMhHXImHrMkpE9RbetdNZW8Yj0EdggMCw'
    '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'
    'tr0h6kM0gGjIh9venGtpB7/ahmh7n63tzdkxhqmoVZSND+0qUcnPq+a9WafyHbqRD+Ehtj2kiXpXPDcD5LtBvNs7ZKWWvv4ig+J1'
    'tRVxukpjQkrYG4eoD9EAoiEf7o3ziZaUKE0/gudSflfsPecxzZNxJdJqI71OutNaRaxcxfze0xnfi/iXZh1GrbpcS8VWaSauWit/'
    'crz0RHmR3X5DfSzkPZFiDqxqtebXVhShPkQDiIZdtK/oVEtRlLVzYsfLT/t10GIlDVZupxwsicrkimUy2FX1y/YfGRlPy6NXbCOP'
    'lmqAFHSrBBMSPBd/v4GoWe0qxVa6OqEm3BsDUR+iAURDPrw3hmtl8Rxl8QhcIHCJQB+BAQJDjrL48dmX+m1EuRbqyyOrzieVhjd7'
    'nebNLqExPDibN5tk4EHXnDc7RfBBa97sk8AH7XmzHwAfdObNijc+6M6btV180Js3y5b4IJ83q3XwIJez5dRsuZwtp2bL5Ww5NVsu'
    'Z8up2XI5W07NlsvZcnK2k3kTCvBBeT/59OgQ3Xt/+A7T3Xb/Daanr4RsPh7dW97SokzVu7tuvow1k09pFUdbcTzpy3ewfvk/UEsD'
    'BBQAAAAAALObkF3G+8DZKAEAACgBAAALAAAAX3JlbHMvLnJlbHPvu788P3htbCB2ZXJzaW9uPSIxLjAiIGVuY29kaW5nPSJ1dGYt'
    'OCI/PjxSZWxhdGlvbnNoaXBzIHhtbG5zPSJodHRwOi8vc2NoZW1hcy5vcGVueG1sZm9ybWF0cy5vcmcvcGFja2FnZS8yMDA2L3Jl'
    'bGF0aW9uc2hpcHMiPjxSZWxhdGlvbnNoaXAgVHlwZT0iaHR0cDovL3NjaGVtYXMub3BlbnhtbGZvcm1hdHMub3JnL29mZmljZURv'
    'Y3VtZW50LzIwMDYvcmVsYXRpb25zaGlwcy9vZmZpY2VEb2N1bWVudCIgVGFyZ2V0PSIveGwvd29ya2Jvb2sueG1sIiBJZD0iUjFk'
    'NWM4ZDljNGE0MjRlYmIiIC8+PC9SZWxhdGlvbnNoaXBzPlBLAwQUAAAACACzm5BdFJlMCjMBAAAwBAAAGgAAAHhsL19yZWxzL3dv'
    'cmtib29rLnhtbC5yZWxzzZNLTsMwEIavYnlPHT+SOKhpN2zYll7AdSYPNYkj24X2bCw4ElfAFIQcxIJNpG7G8j+eX9+MNe+vb+vt'
    'eejRM1jXmbHEdJVgBKM2VTc2JT75+k7i7Wa9g1758MK13eRQKBldiVvvp3tCnG5hUG5lJhhDpjZ2UD5cbUMmpY+qAcKSJCM29sBz'
    'T7S/TPAfR1PXnYYHo08DjP4PY+L8pQeH0V7ZBnyJybn/1lbBC6PHqsQ7xXJdKMkh4ZngQDEiiwH5UAtznqv0FWlExVSmsyqVRUK1'
    'qARfksq1ykL15G346N/TilMRHtVMClkIlfNcyCxdEu/F2KNrAfwc7Uf+bCAc8fQOkglVZLSuq1xQLW8Aj0V4KacHxpk4pJoJrtgN'
    '4PEIL0l5mteUa8pywYviikdme7/5AFBLAwQUAAAACACzm5BdfZsMiyABAABlBAAAEwAAAFtDb250ZW50X1R5cGVzXS54bWzNVE1K'
    'AzEUvsqQrUwyrSAiM9OFulVBLxAyb2ZC80fea23P5sIjeQXTVIqKUEpbcJNHkvf9JSEfb+/1bGVNsYSI2ruGTXjFCnDKd9oNDVtQ'
    'X16zWVu/rANgkVodNmwkCjdCoBrBSuQ+gEs7vY9WUprGQQSp5nIAMa2qK6G8I3BU0oaDtfUd9HJhqLhfpeWtbIKz4nbbt5FqmAzB'
    'aCUpbYul636JlL7vtYLOq4VNEI4hguxwBCBreK7cSu0uMrH4UzOCwcNEv1LxhMw9OOqAO4nHdIhRd1A8yUgP0iY+sTICaW0A+YkT'
    'ZtJ90pTuB7bj5GgDmWZv2FFG6J4pptdz8szfufcZefVxnoEocjk+/08zO/5DjUz/i5HLsxsR+dNoPwFQSwECFAMUAAAACACzm5Bd'
    'eUT7rTUBAACsAgAADwAAAAAAAAAAAAAApIEAAAAAeGwvd29ya2Jvb2sueG1sUEsBAhQDFAAAAAgAs5uQXYuQyJlfAwAAbCQAAA0A'
    'AAAAAAAAAAAAAKSBYgEAAHhsL3N0eWxlcy54bWxQSwECFAMUAAAACACzm5Bd3EBvGgADAADQDQAAEwAAAAAAAAAAAAAApIHsBAAA'
    'eGwvdGhlbWUvdGhlbWUxLnhtbFBLAQIUAxQAAAAIALObkF0NHrnoZwAAAHMAAAAUAAAAAAAAAAAAAACkgR0IAAB4bC9zaGFyZWRT'
    'dHJpbmdzLnhtbFBLAQIUAxQAAAAIALObkF14qCHlKSAAABW/AAAYAAAAAAAAAAAAAACkgbYIAAB4bC93b3Jrc2hlZXRzL3NoZWV0'
    'MS54bWxQSwECFAMUAAAACACzm5BdLMu+akgvAABxNAEAGAAAAAAAAAAAAAAApIEVKQAAeGwvd29ya3NoZWV0cy9zaGVldDIueG1s'
    'UEsBAhQDFAAAAAgAs5uQXSFkDMvqDgAAt1UAABgAAAAAAAAAAAAAAKSBk1gAAHhsL3dvcmtzaGVldHMvc2hlZXQzLnhtbFBLAQIU'
    'AxQAAAAAALObkF3G+8DZKAEAACgBAAALAAAAAAAAAAAAAACkgbNnAABfcmVscy8ucmVsc1BLAQIUAxQAAAAIALObkF0UmUwKMwEA'
    'ADAEAAAaAAAAAAAAAAAAAACkgQRpAAB4bC9fcmVscy93b3JrYm9vay54bWwucmVsc1BLAQIUAxQAAAAIALObkF19mwyLIAEAAGUE'
    'AAATAAAAAAAAAAAAAACkgW9qAABbQ29udGVudF9UeXBlc10ueG1sUEsFBgAAAAAKAAoAjwIAAMBrAAAAAA=='
)

st.title("Isolated Footing Analysis")
with st.expander("Formula symbols, variables, units & IS Code context"):
    st.write("P: service column load (kN); SBC: gross allowable bearing pressure (kN/m²); L, B: footing dimensions (m); cx, cy: column dimensions (m); D: thickness (mm); dx, dy: effective depths (mm); Ast: steel area per metre width (mm²/m).")
    st.write("IS 456:2000: Clause 34 (footings), 26 (detailing), 38 (flexure), 40 (shear), 31.6 (punching). Exact applicability requires independent review.")
st.write("Preliminary analysis of a centrally loaded rectangular isolated footing.")
st.caption("Educational calculation module | Not a construction-ready structural design")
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
        st.caption("The Excel Reference Tables sheet also lists the bond, exposure and soil-bearing data.")
    st.header("5. Engineering Interpretation")
    st.write(f"Adopted rectangular footing: {L:.2f} × {B:.2f} m. Gross service pressure: {qs:.3f} kN/m² against {sbc:.3f} kN/m².")
    st.write("Individual checks are screening results only. Pending checks prevent any overall safety conclusion.")
    st.subheader("Dynamic Excel calculation workbook")
    st.caption("The workbook has the same three sheets as the standalone V2 workbook. Edit yellow cells in Excel to recalculate results, numerical limits, and statuses.")
    use_example_data = st.checkbox("Include illustrative soil and durability data (academic example only)", value=False)
    st.caption("By default, unentered soil, settlement and detailing data are blank and their checks show REVIEW. The example option is not real building data.")
    excel_bytes = build_dynamic_footing_excel(
        dict(P=P,SBC=sbc,L=L,B=B,cx=cx,cy=cy,D=D,density=density,extra=extra,
             fck=fck,fy=fy,cover=cover,px=px,py=py,sx=sx,sy=sy,gamma=gamma),
        use_example_data=use_example_data,
    )
    st.download_button("Download Excel Report (.xlsx)", excel_bytes,
                       "FOUNDAX_AI_Dynamic_Isolated_Footing_v2.xlsx",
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

