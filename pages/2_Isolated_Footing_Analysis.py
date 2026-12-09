import re

import math
import pandas as pd
import streamlit as st

from io import BytesIO
INPUT_HELP = {'P': 'Load transferred by the column before applying a load factor.', 'sbc': 'Maximum gross pressure allowed by the soil investigation.', 'cx': 'Column dimension parallel to footing length.', 'cy': 'Column dimension parallel to footing breadth.', 'L': 'Total footing length in X direction.', 'B': 'Total footing width in Y direction.', 'D': 'Total concrete thickness from top to bottom.', 'density': 'Weight of one cubic metre of concrete.', 'extra': 'Additional uniform permanent load per square metre, excluding footing concrete.', 'fck': 'Characteristic concrete compressive strength; 25 means M25.', 'fy': 'Characteristic steel yield strength; 415 means Fe415.', 'cover': 'Clear distance from bottom concrete surface to nearest steel surface.', 'px': 'Diameter of bars running along length, in the lowest layer.', 'py': 'Diameter of bars running along breadth, above X bars.', 'sx': 'Centre-to-centre gap between bars running along X, measured across Y. 150 mm means 15 cm.', 'sy': 'Centre-to-centre gap between bars running along Y, measured across X.', 'gamma': 'Illustrative factor multiplying service column load.', 'tx': 'Enter independently verified concrete shear strength for X steel percentage and grade; zero leaves check pending.', 'ty': 'Enter independently verified concrete shear strength for Y steel percentage and grade; zero leaves check pending.', 'SBC': 'Maximum gross pressure allowed by the soil investigation.'}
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
        density=st.number_input("Concrete unit weight (kN/m³)",1.0,value=25.0,help='Weight of one cubic metre of concrete.')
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
        tx=st.number_input("Verified Table 19 shear strength X (MPa; 0 = pending)",0.0,value=0.0,help='Enter independently verified concrete shear strength for X steel percentage and grade; zero leaves check pending.')
        st.caption('Enter independently verified concrete shear strength for X steel percentage and grade; zero leaves check pending.')
        ty=st.number_input("Verified Table 19 shear strength Y (MPa; 0 = pending)",0.0,value=0.0,help='Enter independently verified concrete shear strength for Y steel percentage and grade; zero leaves check pending.')
        st.caption('Enter independently verified concrete shear strength for Y steel percentage and grade; zero leaves check pending.')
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
    for axis,a,d,phi,spacing,t,dim,col in [("X",ax,dx,px,sx,tx,L,cx),("Y",ay,dy,py,sy,ty,B,cy)]:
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
        check(f"One-way shear stress {axis}",V/d,t if t>0 else None,"MPa","Table 19; user-verified input")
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
        st.write("Table 19: concrete shear strength depends on grade and tensile steel percentage. Table 20: maximum shear stress. Exact tabulated values not independently verified; no automatic Table 19 lookup is claimed.")
    st.header("5. Engineering Interpretation")
    st.write(f"Adopted rectangular footing: {L:.2f} × {B:.2f} m. Gross service pressure: {qs:.3f} kN/m² against {sbc:.3f} kN/m².")
    st.write("Individual checks are screening results only. Pending checks prevent any overall safety conclusion.")
    inputs=pd.DataFrame(list(dict(P=P,SBC=sbc,L=L,B=B,cx=cx,cy=cy,D=D,density=density,extra=extra,fck=fck,fy=fy,cover=cover,px=px,py=py,sx=sx,sy=sy,gamma=gamma,tx=tx,ty=ty).items()),columns=["Input (units as on form)","Value"])
    inputs["Meaning"] = inputs.iloc[:,0].map(INPUT_HELP)
    out=BytesIO()
    with pd.ExcelWriter(out,engine="openpyxl") as writer:
        for name,df in [("Inputs",inputs),("Geometry",geometry),("Calculations",pd.DataFrame(calculations,columns=["Step","Formula","Substitution","Result","Unit","Purpose"])),("Checks",summary),("Limitations",pd.DataFrame({"Note":["Educational screening only; not for construction. Table 19 values require verification; settlement and detailing pending."]}))]:
            df.to_excel(writer,sheet_name=name,index=False)
        # Linked Excel calculations, retaining the original numerical snapshot.
        wb=writer.book
        ws=wb.create_sheet("Live formulas")
        ws.append(["Parameter", "Working Excel formula / value", "Unit", "Meaning"])
        refs={k:f"Inputs!B{i}" for i,k in enumerate(inputs.iloc[:,0],2)}
        def add(k,expr,unit,meaning):
            expr=re.sub(r"\{(\w+)\}",lambda m:refs[m[1]],expr)
            ws.append([k,"="+expr,unit,meaning]); refs[k]=f"B{ws.max_row}"
        add("A","{L}*{B}","m²","Footing contact area")
        add("w","{density}*{D}/1000+{extra}","kN/m²","Uniform permanent pressure")
        add("W","{w}*{A}","kN","Total uniform permanent load")
        add("required","IF({SBC}>{w},{P}/({SBC}-{w}),NA())","m²","Required area")
        add("qs","{P}/{A}+{w}","kN/m²","Gross bearing pressure")
        add("qu","{gamma}*{P}/{A}","kN/m²","Net factored pressure")
        add("dx","{D}-{cover}-{px}/2","mm","Effective depth X")
        add("dy","{D}-{cover}-{px}-{py}/2","mm","Effective depth Y")
        for a,dim,col in [("x","L","cx"),("y","B","cy")]:
            def f(k,e,u,m): add(k+a,e.replace("@",a),u,m)
            f("a","({"+dim+"}-{"+col+"})/2","m","Projection")
            f("M","{qu}*{a@}^2/2","kN·m/m","Bending demand")
            f("V","{qu}*MAX({a@}-{d@}/1000,0)","kN/m","Shear force")
            f("ast","PI()*{p@}^2*1000/(4*{s@})","mm²/m","Provided steel")
            f("pt","100*{ast@}/(1000*{d@})","%","Steel percentage")
            f("xu","0.87*{fy}*{ast@}/(0.36*{fck}*1000)","mm","Neutral axis")
            f("cap","IF({xu@}/{d@}<=IF({fy}=415,0.48,0.46),0.87*{fy}*{ast@}*({d@}-0.42*{xu@})/1000000,NA())","kN·m/m","Flexural resistance")
            f("tau","{V@}/{d@}","MPa","Shear stress")
            f("minsteel","0.0012*1000*{D}","mm²/m","Minimum steel screening")
            f("maxspacing","MIN(3*{d@},300)","mm","Spacing screening")
            f("bendingstatus",'IFERROR(IF({M@}<={cap@},"PASS","FAIL"),"REVIEW")',"","Bending screening")
            f("shearstatus",'IF({t@}>0,IF({tau@}<={t@},"PASS","FAIL"),"REVIEW")',"","Shear screening")
            f("steelstatus",'IF({ast@}>={minsteel@},"PASS","FAIL")',"","Minimum steel screening")
            f("spacingstatus",'IF({s@}<={maxspacing@},"PASS","FAIL")',"","Spacing screening")
        add("dp","MIN({dx},{dy})/1000","m","Punching effective depth")
        add("u","2*({cx}+{cy}+2*{dp})","m","Critical perimeter")
        add("Vp","IF(AND({cx}+{dp}<{L},{cy}+{dp}<{B}),{qu}*({A}-({cx}+{dp})*({cy}+{dp})),NA())","kN","Punching force")
        add("pstress","{Vp}/({u}*{dp}*1000)","MPa","Punching stress")
        add("plimit","MIN(1,0.5+MIN({cx},{cy})/MAX({cx},{cy}))*0.25*SQRT({fck})","MPa","Punching screening limit")
        add("pstatus",'IFERROR(IF({pstress}<={plimit},"PASS","FAIL"),"REVIEW")',"","Punching screening")
        add("bearingstatus",'IF({qs}<={SBC},"PASS","FAIL")',"","Bearing screening")
        add("coverstatus",'IF({cover}>=50,"PASS","FAIL")',"","Cover screening")
        # All report sheets reference the same editable Inputs sheet.
        from openpyxl.workbook.properties import CalcProperties
        wb.calculation=CalcProperties(calcMode="auto",fullCalcOnLoad=True,forceFullCalc=True)
        def link(k):
            r=refs[k]
            return r if r.startswith("Inputs!") else "'Live formulas'!"+r
        def expr(e):
            return re.sub(r"\{(\w+)\}",lambda m:link(m[1]),e)
        # Reject invalid geometry rather than showing misleading PASS results.
        valid=expr('AND({P}>0,{SBC}>0,{L}>{cx},{B}>{cy},{cx}>0,{cy}>0,{dx}>0,{dy}>0,{sx}>{px},{sy}>{py},{px}>0,{py}>0,{density}>0,{extra}>=0,{cover}>=0,{gamma}>=1,OR({fy}=415,{fy}=500),OR({fck}=20,{fck}=25,{fck}=30,{fck}=35,{fck}=40))')
        def result(k): return '=IFERROR(IF('+valid+','+link(k)+',"INVALID INPUT"),"REVIEW")'
        g=wb['Geometry']
        for i,k in enumerate(['L','B','cx','cy','D','dx','dy','ax','ay'],2): g.cell(i,2,result(k))
        c=wb['Calculations']; c.delete_rows(2,c.max_row)
        specs=[('Required footing area','required','{P}/({SBC}-{w})'),('Rectangular footing area','A','{L}*{B}'),('Uniform permanent pressure','w','{density}*{D}/1000+{extra}'),('Total permanent load','W','{w}*{A}'),('Gross bearing pressure','qs','{P}/{A}+{w}'),('Net factored pressure','qu','{gamma}*{P}/{A}')]
        for a,dim,col in [('x','L','cx'),('y','B','cy')]:
            for label,k,e in [('Projection','a','({'+dim+'}-{'+col+'})/2'),('Effective depth','d','{D}-{cover}-{px}/2' if a=='x' else '{D}-{cover}-{px}-{py}/2'),('Bending demand','M','{qu}*{a@}^2/2'),('Shear force','V','{qu}*MAX({a@}-{d@}/1000,0)'),('Provided steel','ast','PI()*{p@}^2*1000/(4*{s@})'),('Steel percentage','pt','100*{ast@}/(1000*{d@})'),('Neutral axis','xu','0.87*{fy}*{ast@}/(0.36*{fck}*1000)'),('Flexural capacity','cap','0.87*{fy}*{ast@}*({d@}-0.42*{xu@})/1000000'),('Shear stress','tau','{V@}/{d@}'),('Minimum steel','minsteel','0.0012*1000*{D}'),('Maximum spacing','maxspacing','MIN(3*{d@},300)')]:
                specs.append((label+' '+a.upper(),k+a,e.replace('@',a)))
        specs += [('Punching depth','dp','MIN({dx},{dy})/1000'),('Critical perimeter','u','2*({cx}+{cy}+2*{dp})'),('Punching force','Vp','{qu}*({A}-({cx}+{dp})*({cy}+{dp}))'),('Punching stress','pstress','{Vp}/({u}*{dp}*1000)'),('Punching limit','plimit','MIN(1,0.5+MIN({cx},{cy})/MAX({cx},{cy}))*0.25*SQRT({fck})')]
        for label,k,e in specs:
            parts=re.split(r"(\{\w+\})",e)
            sub='=IFERROR('+ '&'.join('TEXT('+link(t[1:-1])+',"0.000")' if t.startswith('{') else '"'+t+'"' for t in parts if t) +',"REVIEW")'
            rr=int(refs[k][1:]); c.append([label,e.replace('{','').replace('}',''),sub,result(k),ws.cell(rr,3).value,ws.cell(rr,4).value])
        checks=wb['Checks']; checks.delete_rows(2,checks.max_row)
        def report(name,k,limit,unit,reference,minimum=False,pending=False):
            r=checks.max_row+1
            v=result(k) if k else 'REVIEW'; lim=result(limit) if isinstance(limit,str) else limit
            status='REVIEW' if pending else '=IFERROR(IF(AND(ISNUMBER(B'+str(r)+'),ISNUMBER(C'+str(r)+')),IF(B'+str(r)+('>=' if minimum else '<=')+'C'+str(r)+',"PASS","FAIL"),"REVIEW"),"REVIEW")'
            checks.append([name,v,lim,unit,reference,status])
        report('Gross bearing','qs','SBC','kN/m²','Geotechnical SBC')
        for a in ['x','y']:
            report('Bending '+a,'M'+a,'cap'+a,'kN·m/m','IS 456 cl. 38; screening')
            report('One-way shear '+a,'tau'+a,'t'+a,'MPa','Table 19: reverify for edited grade and steel percentage',pending=True)
            report('Minimum steel '+a,'ast'+a,'minsteel'+a,'mm²/m','Slab minimum screening',True)
            report('Bar spacing '+a,'s'+a,'maxspacing'+a,'mm','Slab spacing screening')
        report('Punching shear','pstress','plimit','MPa','IS 456 cl. 31.6; screening')
        report('Cover','cover',50,'mm','Exposure review',True)
        for name in ['Development length and anchorage','Settlement','Column-footing load transfer','Complete detailing and load combinations']:
            report(name,None,None,'—','Independent review required',pending=True)
        # Live formula checks must also avoid stale shear limits and invalid inputs.
        for k in ['shearstatusx','shearstatusy']: ws[refs[k]]='REVIEW'
        for k,r in refs.items():
            if r.startswith('Inputs!'): continue
            cell=ws[r]
            if cell.data_type=='f': cell.value='=IFERROR(IF('+valid+','+cell.value[1:]+',"INVALID INPUT"),"REVIEW")' if k not in ['dx','dy'] else cell.value
        # The geometry validity expression depends on dx/dy, which remain raw formulas.
        wb['Limitations'].append(['Edit yellow Inputs cells only. Table 19 limits must be independently reverified after changes; one-way shear status remains REVIEW.'])
        wb['Inputs'].cell(1,4,'Unit')
        for i,u0 in enumerate(['kN','kN/m²','m','m','m','m','mm','kN/m³','kN/m²','MPa','MPa','mm','mm','mm','mm','mm','—','MPa','MPa'],2): wb['Inputs'].cell(i,4,u0)
        ws.append(["Pending engineering checks", "Settlement, anchorage, load transfer and full detailing require independent review."])
        parameter_names = {'P': 'Column Service Load', 'SBC': 'Allowable Gross Soil Bearing Pressure', 'L': 'Footing Length', 'B': 'Footing Breadth', 'cx': 'Column Length – X Direction', 'cy': 'Column Breadth – Y Direction', 'D': 'Overall Footing Thickness', 'density': 'Concrete Unit Weight', 'extra': 'Additional Permanent Pressure', 'fck': 'Concrete Compressive Strength', 'fy': 'Steel Yield Strength', 'cover': 'Clear Cover', 'px': 'Bar Diameter – X Direction', 'py': 'Bar Diameter – Y Direction', 'sx': 'Bar Spacing – X Direction', 'sy': 'Bar Spacing – Y Direction', 'gamma': 'Assumed Load Multiplier', 'tx': 'Entered Concrete Shear Strength – X Direction', 'ty': 'Entered Concrete Shear Strength – Y Direction', 'A': 'Provided Footing Area', 'w': 'Uniform Permanent Pressure', 'W': 'Total Uniform Permanent Load', 'required': 'Required Footing Area', 'qs': 'Gross Service Bearing Pressure', 'qu': 'Net Factored Soil Pressure', 'dp': 'Punching Effective Depth', 'u': 'Critical Punching Perimeter', 'Vp': 'Punching Shear Force', 'pstress': 'Punching Shear Stress', 'plimit': 'Punching Shear Screening Limit', 'pstatus': 'Punching Shear Check', 'bearingstatus': 'Bearing Pressure Check', 'coverstatus': 'Clear Cover Check', 'dx': 'Effective Depth – X Direction', 'ax': 'Cantilever Projection – X Direction', 'Mx': 'Bending Moment Demand – X Direction', 'Vx': 'One-Way Shear Force – X Direction', 'astx': 'Provided Reinforcement Area – X Direction', 'ptx': 'Reinforcement Percentage – X Direction', 'xux': 'Neutral Axis Depth – X Direction', 'capx': 'Flexural Moment Capacity – X Direction', 'taux': 'Nominal Shear Stress – X Direction', 'minsteelx': 'Minimum Reinforcement Area – X Direction', 'maxspacingx': 'Maximum Bar Spacing – X Direction', 'bendingstatusx': 'Bending Check – X Direction', 'shearstatusx': 'One-Way Shear Check – X Direction', 'steelstatusx': 'Minimum Reinforcement Check – X Direction', 'spacingstatusx': 'Bar Spacing Check – X Direction', 'dy': 'Effective Depth – Y Direction', 'ay': 'Cantilever Projection – Y Direction', 'My': 'Bending Moment Demand – Y Direction', 'Vy': 'One-Way Shear Force – Y Direction', 'asty': 'Provided Reinforcement Area – Y Direction', 'pty': 'Reinforcement Percentage – Y Direction', 'xuy': 'Neutral Axis Depth – Y Direction', 'capy': 'Flexural Moment Capacity – Y Direction', 'tauy': 'Nominal Shear Stress – Y Direction', 'minsteely': 'Minimum Reinforcement Area – Y Direction', 'maxspacingy': 'Maximum Bar Spacing – Y Direction', 'bendingstatusy': 'Bending Check – Y Direction', 'shearstatusy': 'One-Way Shear Check – Y Direction', 'steelstatusy': 'Minimum Reinforcement Check – Y Direction', 'spacingstatusy': 'Bar Spacing Check – Y Direction'}
        for sheet in (wb["Inputs"], ws):
            for row in sheet.iter_rows(min_row=2,max_col=1):
                cell=row[0]
                if cell.value in parameter_names:
                    cell.value=parameter_names[cell.value]+" ("+cell.value+")"
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
        for sheet in wb:
            sheet.freeze_panes="B2"
            for cell in sheet[1]:
                cell.font=Font(bold=True,color="FFFFFF")
                cell.fill=PatternFill("solid",fgColor="17365D")
            for col in sheet.columns:
                letter=col[0].column_letter
                sheet.column_dimensions[letter].width=min(75,max(16,max(len(str(c.value or "")) for c in col)+2))
            for row in sheet.iter_rows(min_row=2):
                for cell in row:
                    cell.alignment=Alignment(vertical="top",wrap_text=True)
                    if cell.data_type=="f": cell.number_format="0.000"
        for cell in wb["Inputs"]["B"][1:]: cell.fill=PatternFill("solid",fgColor="FFF2CC")
    st.caption("Excel: edit Inputs to recalculate linked report sheets. Educational use only.")
    st.download_button("Download Excel Report (.xlsx)",out.getvalue(),"FOUNDAX_Isolated_Footing.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    # ======================================
    # 9. LIMITATIONS
    # ======================================

    st.header("6. Assumptions and Limitations")

    st.warning(
        "The analysis assumes a centrally loaded "
        "rectangular footing and uniform soil pressure. "
        "It omits complete treatment of footing "
        "nonuniform soil overburden, load eccentricity, "
        "settlement, detailed reinforcement, structural "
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

