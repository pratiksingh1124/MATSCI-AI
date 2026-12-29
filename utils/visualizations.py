from __future__ import annotations

import math
import plotly.graph_objects as go

COLORS={"Ge":"#48afa5","Sb":"#e4a447","Te":"#9c8ee8"}

def _layout(fig:go.Figure,theme:str,height:int=320)->go.Figure:
    dark=theme=="dark"; ink="#e8f0f2" if dark else "#24363b"; grid="#30434a" if dark else "#dce5e2"; surface="#121e24" if dark else "#ffffff"
    fig.update_layout(height=height,margin=dict(l=18,r=24,t=48,b=25),paper_bgcolor=surface,plot_bgcolor=surface,font=dict(family="Inter, system-ui, sans-serif",color=ink),hoverlabel=dict(bgcolor="#20343c" if dark else "#102c2e",font_color="#f3f8f8"),colorway=["#4dbbad","#e4a447","#9c8ee8"])
    fig.update_xaxes(gridcolor=grid,zerolinecolor=grid,linecolor=grid)
    fig.update_yaxes(gridcolor=grid,zerolinecolor=grid,linecolor=grid)
    return fig

def composition_figure(fractions:dict[str,float],theme:str="light")->go.Figure:
    labels=list(fractions); values=[fractions[x]*100 for x in labels]
    fig=go.Figure(go.Bar(x=values,y=labels,orientation="h",marker_color="#4dbbad" if theme=="dark" else "#087e78",marker_line_width=0,text=[f"{v:.1f}%" for v in values],textposition="outside",textfont=dict(color="#e8f0f2" if theme=="dark" else "#24363b"),hovertemplate="%{y}: %{x:.2f}%<extra>Atomic fraction</extra>"))
    fig.update_layout(title="Atomic composition",xaxis_title="Atomic fraction (%)",yaxis_title="",yaxis=dict(autorange="reversed",showgrid=False),showlegend=False)
    return _layout(fig,theme,max(230,75+40*len(labels)))

def bandgap_gauge(value:float,theme:str="light")->go.Figure:
    upper=max(8,math.ceil(value*1.25)); ink="#e8f0f2" if theme=="dark" else "#24363b"
    fig=go.Figure(go.Indicator(mode="gauge+number",value=max(0,value),number={"suffix":" eV","valueformat":".3f","font":{"size":28,"color":ink}},title={"text":"Predicted bandgap · composition model","font":{"size":14,"color":ink}},gauge={"axis":{"range":[0,upper],"ticksuffix":" eV","tickcolor":ink},"bar":{"color":"#4dbbad" if theme=="dark" else "#087e78","thickness":.23},"bgcolor":"#263940" if theme=="dark" else "#e8efed","borderwidth":0,"steps":[{"range":[0,upper*.125],"color":"#1c3339" if theme=="dark" else "#e7f1ee"},{"range":[upper*.125,upper*.375],"color":"#23423f" if theme=="dark" else "#d6e9e4"},{"range":[upper*.375,upper],"color":"#2b514c" if theme=="dark" else "#c5e0d9"}] }))
    return _layout(fig,theme,290)

def gst_structure(state:str,theme:str="light")->go.Figure:
    points=["Ge"]*2+["Sb"]*2+["Te"]*5; coords=[]
    for i in range(9):
        if state=="Crystalline": x=(i%3)*1.35+((i//3)%2)*.18; y=(i//3)*1.1
        else: x=((i*37)%17)/5.2+math.sin(i*2.3)*.18; y=((i*23)%13)/4.7+math.cos(i*1.7)*.14
        coords.append((x,y))
    edges=[(i,j) for i in range(9) for j in range(i+1,9) if math.dist(coords[i],coords[j])<(1.65 if state=="Crystalline" else 1.25)]
    fig=go.Figure(); edge="#739098" if theme=="dark" else "#aec4bd"
    for i,j in edges: fig.add_trace(go.Scatter(x=[coords[i][0],coords[j][0]],y=[coords[i][1],coords[j][1]],mode="lines",line=dict(color=edge,width=1.2),hoverinfo="skip",showlegend=False))
    for symbol in ("Ge","Sb","Te"):
        ids=[i for i,x in enumerate(points) if x==symbol]
        fig.add_trace(go.Scatter(x=[coords[i][0] for i in ids],y=[coords[i][1] for i in ids],mode="markers+text",text=[symbol]*len(ids),textposition="middle center",textfont=dict(size=9,color="white"),marker=dict(size=34,color=COLORS[symbol],line=dict(color="#102128" if theme=="dark" else "white",width=2)),name=symbol,hovertemplate="%{text} · conceptual schematic<extra></extra>"))
    fig.update_layout(title=f"Conceptual arrangement · {state.lower()}",xaxis=dict(visible=False),yaxis=dict(visible=False,scaleanchor="x",scaleratio=1),legend=dict(orientation="h",y=-.12),showlegend=True)
    return _layout(fig,theme,375)

def gst_resistance_figure(state:str,theme:str="light")->go.Figure:
    """Illustrative normalized contrast only; values are not measured resistance."""
    dark=theme=="dark"
    surface="#192830" if dark else "#ffffff"
    ink="#e8f0f2" if dark else "#24363b"
    selected="#4dbbad" if dark else "#087e78"
    muted="#51666b" if dark else "#aabbb7"
    phases=["Amorphous", "Crystalline"]
    # Dimensionless teaching indices communicate relative contrast, not a device ratio.
    values=[1.0, 0.25]
    fig=go.Figure()
    for phase,value in zip(phases,values):
        active=phase==state
        fig.add_trace(go.Bar(
            x=[phase], y=[value],
            marker_color=selected if active else muted,
            marker_line=dict(color=selected if active else muted,width=2 if active else 0),
            text=["higher" if phase=="Amorphous" else "lower"],
            textposition="outside",
            name=phase,
            hovertemplate=f"{phase}<br>Illustrative relative level: {value:g}<extra>Not measured resistance</extra>",
            showlegend=False,
        ))
    fig.update_layout(
        title="Resistance contrast · normalized illustration",
        xaxis_title="GST phase", yaxis_title="Illustrative relative resistance index",
        yaxis=dict(range=[0,1.25],showticklabels=False,showgrid=False,zeroline=False),
        bargap=.48, annotations=[dict(
            x=.5,y=-.25,xref="paper",yref="paper",showarrow=False,
            text="Relative contrast only · no units · not a measured device ratio",
            font=dict(size=11,color=ink),
        )],
    )
    return _layout(fig,theme,330)


def comparison_figure(records:list[dict],property_name:str|None=None,theme:str="light")->go.Figure|None:
    properties={}
    for rec in records:
        for item in rec["properties"]:
            try: value=float(item["Value"])
            except (ValueError,TypeError): continue
            if not math.isfinite(value): continue
            properties.setdefault(item["Property"],[]).append((rec["formula"],value,item["Unit"]))
    shared={k:v for k,v in properties.items() if len(v)>=2}
    if property_name: shared={k:v for k,v in shared.items() if k==property_name}
    if not shared: return None
    name,items=next(iter(shared.items())); unit=items[0][2]
    if any(row[2]!=unit for row in items): return None
    values=dict((f,v) for f,v,_ in items); materials=[r["formula"] for r in records if r["formula"] in values]
    fig=go.Figure(go.Bar(x=materials,y=[values[m] for m in materials],marker_color="#4dbbad" if theme=="dark" else "#087e78",marker_line_width=0,text=[f"{values[m]:g}" for m in materials],textposition="outside",hovertemplate="%{x}<br>%{y:.5g} "+unit+"<extra>"+name+"</extra>"))
    fig.update_layout(title=f"Shared sourced property: {name}",xaxis_title="Material",yaxis_title=f"{name} ({unit})",showlegend=False)
    return _layout(fig,theme,350)
