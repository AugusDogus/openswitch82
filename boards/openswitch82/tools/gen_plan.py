#!/usr/bin/env python3
"""Generates plan.json (schematic plan) and expect.net (expected netlist) for OpenSwitch 8:2."""
import json, os, collections
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R="Device:R_Small_US"; C="Device:C_Small"; TVS="Device:D_TVS_Small"
FP={"R":"Resistor_SMD:R_0603_1608Metric","C":"Capacitor_SMD:C_0603_1608Metric","C8":"Capacitor_SMD:C_0805_2012Metric"}
RM={"75R":("0603WAF750JT5E","C4275"),"100k":("0603WAF1003T5E","C25803"),"1k":("0603WAF1001T5E","C21190"),
    "300R":("0603WAF3000T5E","C23025"),"100R":("0603WAF1000T5E","C22775"),"10k":("0603WAF1002T5E","C25804"),
    "5.1k":("0603WAF5101T5E","C23186"),"47k":("0603WAF4702T5E","C25819"),"240k":("0603WAF2403T5E","C4197")}
CM={"100nF":("CL10B104KB8NNNC","C1591"),"1uF":("CL10A105KB8NNNC","C15849"),"4.7uF":("CL10A475KO8NNNC","C19666"),
    "10uF":("CL21A106KAYNNNE","C15850"),"150pF":("CL10C151JB8NNNC","C37298"),"10pF":("CL10C100JB8NNNC","C1634"),"2.2uF":("CL10A225KO8NNNC","C23630")}
cnt=collections.Counter(); nets=collections.defaultdict(list)
def ref(p): cnt[p]+=1; return f"{p}{cnt[p]}"
def net(n,*pins): nets[n]+=pins
def res(v,at,rot=0,**k):
    m,l=RM[v]; return dict(ref=ref("R"),lib=R,value=v,at=at,rot=rot,fp=FP["R"],mpn=m,fields={"LCSC":l},**k)
def cap(v,at,rot=0,**k):
    m,l=CM[v]; return dict(ref=ref("C"),lib=C,value=v,at=at,rot=rot,fp=FP["C8" if v=="10uF" else "C"],mpn=m,fields={"LCSC":l},**k)
def tvs(at): return dict(ref=ref("D"),lib=TVS,value="H5VSD3B",at=at,rot=90,fp="Diode_SMD:D_SOD-323",mpn="H5VSD3B",fields={"LCSC":"C20615806"})
def block(title,color): return dict(title=title,color=color,parts=[],wires=[],power=[],labels=[],nc=[],flags=[])
SIG=[("Y","RCJ-026","GREEN"),("PB","RCJ-025","BLUE"),("PR","RCJ-022","RED"),("CV","RCJ-024","YELLOW"),("L","RCJ-023","WHITE"),("R","RCJ-022","RED")]
def jack(r,s,at):
    return dict(ref=r,lib="Connector:Conn_Coaxial",value=f"{s[1]} {s[2]}",at=at,mirror="y",text="left",fp="openswitch82:RCA_SameSky_RCJ-02x_Vertical",mpn=s[1],fields={"Manufacturer":"Same Sky"})
blocks=[]
# ---- inputs -------------------------------------------------------------
for i in range(1,9):
    b=block(f"INPUT {i}","blue" if i%2 else "teal")
    for k,s in enumerate(SIG):
        y=k*12; n=f"IN{i}_{s[0]}"; j=f"J{i}{k+1}"; video=k<4; sense=s[0] in("Y","CV")
        b["parts"].append(jack(j,s,[0,y])); d=tvs([10,y+2]); b["parts"].append(d)
        r=res("75R" if video else "100k",[22,y+2]); b["parts"].append(r)
        end=32 if sense else 28
        b["wires"]+= [[f"{j}.1",f"{d['ref']}.2"],[f"{d['ref']}.2",f"{r['ref']}.1"],[f"{r['ref']}.1",[end if not sense else 32,y]],
                      [f"{j}.2",f"{d['ref']}.1"],[f"{d['ref']}.1",f"{r['ref']}.2"]]
        b["power"].append(dict(pin=f"{j}.2",net="GND"))
        net(n,f"{j}.1",f"{d['ref']}.2",f"{r['ref']}.1"); net("GND",f"{j}.2",f"{d['ref']}.1",f"{r['ref']}.2")
        if sense:
            t=res("1k",[32,y+2]); b["parts"].append(t)
            b["wires"].append([f"{t['ref']}.1",[36,y]]); b["labels"].append(dict(at=[36,y],net=n,dir="right"))
            b["labels"].append(dict(pin=f"{t['ref']}.2",net=f"SNS{i}_{s[0]}")) if False else None
            b["wires"].append([f"{t['ref']}.2",[36,y+4]]); b["labels"].append(dict(at=[36,y+4],net=f"SNS{i}_{s[0]}",dir="right"))
            net(n,f"{t['ref']}.1"); net(f"SNS{i}_{s[0]}",f"{t['ref']}.2")
        else: b["labels"].append(dict(at=[28,y],net=n,dir="right"))
    blocks.append(b)
b_in=blocks[:]; blocks=[]
CH=["13","14","15","12","1","5","2","4"]   # mux channel -> pin
def mux(b,u,val,mpn,lcsc,at,innet,sel,en,vcc,vee):
    b["parts"].append(dict(ref=u,lib="74xx:74HC4051",value=val,at=at,mirror="y",text="above",fp="Package_SO:TSSOP-16_4.4x5mm_P0.65mm",mpn=mpn,fields={"LCSC":lcsc}))
    for k,p in enumerate(CH): b["labels"].append(dict(pin=f"{u}.{p}",net=innet(k+1))); net(innet(k+1),f"{u}.{p}")
    for p,n in zip(("11","10","9"),sel): b["labels"].append(dict(pin=f"{u}.{p}",net=n)); net(n,f"{u}.{p}")
    if en=="GND": b["power"].append(dict(pin=f"{u}.6",net="GND"))
    else: b["labels"].append(dict(pin=f"{u}.6",net=en))
    net(en,f"{u}.6"); net(vcc,f"{u}.16"); net(vee,f"{u}.7"); net("GND",f"{u}.8")
    b["power"]+= [dict(pin=f"{u}.16",net=vcc),dict(pin=f"{u}.8",net="GND")]
    x,y=at; b["wires"].append([f"{u}.7",[x-2,y+14],[x-6,y+14]]); b["power"].append(dict(at=[x-6,y+14],net=vee))
def bank(b,x,y,items):
    """decoupling caps, each with its own rail; items: (value, rail) ; negative rail caps are drawn with GND on top wire"""
    pos=[v for v in items if not v[1].startswith("-")]; neg=[v for v in items if v[1].startswith("-")]
    for grp,isneg in((pos,False),(neg,True)):
        if not grp: continue
        rs=[]
        for v,rail in grp:
            c=cap(v,[x,y]); b["parts"].append(c); rs.append(c["ref"]); x+=8
            net(rail,f"{c['ref']}.{'2' if isneg else '1'}"); net("GND",f"{c['ref']}.{'1' if isneg else '2'}")
        rail=grp[0][1]
        for a,z in zip(rs,rs[1:]): b["wires"]+= [[f"{a}.1",f"{z}.1"],[f"{a}.2",f"{z}.2"]]
        if isneg:
            x0=x-8*len(grp); b["wires"].append([f"{rs[0]}.1",[x0-4,y-2],[x0-4,y+2]]); b["power"]+= [dict(at=[x0-4,y+2],net="GND"),dict(pin=f"{rs[0]}.2",net=rail)]
        else: b["power"]+= [dict(pin=f"{rs[0]}.1",net=rail),dict(pin=f"{rs[0]}.2",net="GND")]
        x+=6
V,E_="+5VA","-4VA"
SEL=["MUX_A0","MUX_A1","MUX_A2"]; SSEL=["SNS_A0","SNS_A1","SNS_A2"]
# ---- video channels ------------------------------------------------------
for k,(s,name) in enumerate([("Y","Y / G"),("PB","PB / B"),("PR","PR / R"),("CV","COMPOSITE")]):
    b=block(f"VIDEO {name}: 8:1 MUX + 6 dB DRIVER","green"); u=f"U{k+1}"; a=f"U{k+11}"
    mux(b,u,"DG4051E","DG4051EEQ-T1-GE3","C511593",[0,0],lambda i,s=s:f"IN{i}_{s}",SEL,"VID_EN_N",V,E_)
    rb=res("10k",[24,-4]); ax=36
    b["parts"].append(rb)
    b["parts"].append(dict(ref=a,lib="Amplifier_Operational:OPA890xD",value="LMH6720",at=[ax,-4],text="right" if False else "above",fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",mpn="LMH6720MAX/NOPB",fields={"LCSC":"C2678518"}))
    rf=res("300R",[ax,12],90); rg=res("300R",[28,16]); cp=cap("10pF",[18,16]); cp["value"]="10pF DNP"
    oa=res("75R",[54,-4],90); ob=res("75R",[54,4],90)
    b["parts"]+= [rf,rg,cp,oa,ob]
    b["wires"]+= [[f"{u}.3",f"{rb['ref']}.1"],[f"{rb['ref']}.1",f"{a}.3"],
        [f"{a}.2",[28,-2],[28,12]],[[28,12],f"{rf['ref']}.1"],[[28,12],f"{rg['ref']}.1"],[[28,12],[18,12],f"{cp['ref']}.1"],[f"{cp['ref']}.2",f"{rg['ref']}.2"],
        [f"{rf['ref']}.2",[46,12],[46,4]],[[46,4],[46,-4]],[f"{a}.6",[46,-4]],[[46,-4],f"{oa['ref']}.1"],[[46,4],f"{ob['ref']}.1"],
        [f"{a}.8",[ax,4],[ax+6,4]]]
    b["power"]+= [dict(pin=f"{rb['ref']}.2",net="GND"),dict(pin=f"{rg['ref']}.2",net="GND"),dict(pin=f"{a}.7",net=V),dict(pin=f"{a}.4",net=E_),dict(at=[ax+6,4],net=V)]
    b["labels"]+= [dict(pin=f"{oa['ref']}.2",net=f"OUTA_{s}"),dict(pin=f"{ob['ref']}.2",net=f"OUTB_{s}"),dict(at=[14,-6],net=f"MX_{s}",dir="top")] if False else [dict(pin=f"{oa['ref']}.2",net=f"OUTA_{s}"),dict(pin=f"{ob['ref']}.2",net=f"OUTB_{s}")]
    net(f"-:MX_{s}",f"{u}.3",f"{rb['ref']}.1",f"{a}.3"); net("GND",f"{rb['ref']}.2",f"{rg['ref']}.2",f"{cp['ref']}.2")
    net(f"-:FB_{s}",f"{a}.2",f"{rf['ref']}.1",f"{rg['ref']}.1",f"{cp['ref']}.1"); net(f"-:VO_{s}",f"{a}.6",f"{rf['ref']}.2",f"{oa['ref']}.1",f"{ob['ref']}.1")
    net(V,f"{a}.7",f"{a}.8"); net(E_,f"{a}.4"); net(f"OUTA_{s}",f"{oa['ref']}.2"); net(f"OUTB_{s}",f"{ob['ref']}.2")
    bank(b,0,30,[("100nF",V),("100nF",V),("4.7uF",V),("100nF",E_),("100nF",E_),("4.7uF",E_)])
    blocks.append(b)
# ---- audio ---------------------------------------------------------------
for k,(s,name) in enumerate([("L","LEFT"),("R","RIGHT")]):
    b=block(f"AUDIO {name}: 8:1 MUX + BUFFERS","magenta"); u=f"U{k+5}"; a=f"U{k+15}"
    mux(b,u,"74HCT4051","74HCT4051PW,118","C192055",[0,0],lambda i,s=s:f"IN{i}_{s}",SEL,"AUD_EN_N",V,E_)
    rb=res("100k",[24,-4]); b["parts"].append(rb)
    b["wires"]+= [[f"{u}.3",f"{rb['ref']}.1"],[f"{rb['ref']}.1",[30,-6]]]; b["power"].append(dict(pin=f"{rb['ref']}.2",net="GND")); net("GND",f"{rb['ref']}.2")
    pins=[f"{u}.3",f"{rb['ref']}.1"]
    for un,(pp,pn,po),y,o in((1,("3","2","1"),-4,"A"),(2,("5","6","7"),12,"B")):
        b["parts"].append(dict(ref=a,unit=un,lib="Amplifier_Operational:OPA1678",value="TLV9162",at=[42,y],text="above",fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",mpn="TLV9162IDR",fields={"LCSC":"C4368076"}))
        ro=res("100R",[58,y],90); b["parts"].append(ro)
        b["wires"]+= [[f"{a}.{po}",f"{ro['ref']}.1"],[[50,y],[50,y+6],[34,y+6],[34,y+2],f"{a}.{pn}"]]
        b["labels"].append(dict(pin=f"{ro['ref']}.2",net=f"OUT{o}_{s}")); net(f"OUT{o}_{s}",f"{ro['ref']}.2")
        net(f"-:AO{o}_{s}",f"{a}.{po}",f"{a}.{pn}",f"{ro['ref']}.1"); pins.append(f"{a}.{pp}")
    b["wires"]+= [[[30,-6],f"{a}.3"],[[30,-6],[30,10],f"{a}.5"]]; net(f"-:MX_{s}",*pins)
    b["parts"].append(dict(ref=a,unit=3,lib="Amplifier_Operational:OPA1678",value="TLV9162",at=[60,28],text="right"))
    b["power"]+= [dict(pin=f"{a}.8",net=V),dict(pin=f"{a}.4",net=E_)]; net(V,f"{a}.8"); net(E_,f"{a}.4")
    bank(b,0,28,[("100nF",V),("100nF",V),("100nF",E_),("100nF",E_)])
    blocks.append(b)
# ---- sync sense ----------------------------------------------------------
for k,(s,name,out) in enumerate([("Y","Y","SYNC_Y"),("CV","COMPOSITE","SYNC_CV")]):
    b=block(f"SYNC SENSE {name}: SCANNING MUX","orange"); u=f"U{k+7}"
    mux(b,u,"74HCT4051","74HCT4051PW,118","C192055",[0,0],lambda i,s=s:f"SNS{i}_{s}",SSEL,"GND",V,E_)
    cf=cap("150pF",[24,-4]); cc=cap("100nF",[36,-6],90); rs=res("1k",[56,-6],90); rb=res("47k",[46,-4])
    b["parts"]+= [cf,cc,rb,rs]
    b["wires"]+= [[f"{u}.3",f"{cf['ref']}.1"],[f"{cf['ref']}.1",f"{cc['ref']}.1"],[f"{cc['ref']}.2",f"{rb['ref']}.1"],[f"{rb['ref']}.1",f"{rs['ref']}.1"],[f"{rb['ref']}.2",[46,2]]]
    b["power"]+= [dict(pin=f"{cf['ref']}.2",net="GND")]
    b["labels"]+= [dict(pin=f"{rs['ref']}.2",net=out),dict(at=[46,2],net="VBIAS",dir="right")]
    net(f"-:SM_{s}",f"{u}.3",f"{cf['ref']}.1",f"{cc['ref']}.1"); net(f"-:SA_{s}",f"{cc['ref']}.2",f"{rb['ref']}.1",f"{rs['ref']}.1")
    net("GND",f"{cf['ref']}.2"); net(out,f"{rs['ref']}.2"); net("VBIAS",f"{rb['ref']}.2")
    bank(b,0,28,[("100nF",V),("100nF",E_)])
    if k==0:
        r1=res("10k",[44,26]); r2=res("10k",[44,34]); c1=cap("1uF",[54,34]); b["parts"]+= [r1,r2,c1]
        b["wires"]+= [[f"{r1['ref']}.2",[44,30]],[[44,30],f"{r2['ref']}.1"],[[44,30],[54,30]],[[54,30],f"{c1['ref']}.1"],[[54,30],[60,30]],[f"{r2['ref']}.2",f"{c1['ref']}.2"]]
        b["wires"]=[w for w in b["wires"] if w not in ([f"{r1['ref']}.2",[44,30]],[[44,30],f"{r2['ref']}.1"])]+[[f"{r1['ref']}.2",f"{r2['ref']}.1"]]
        b["power"]+= [dict(pin=f"{r1['ref']}.1",net="+3V3"),dict(pin=f"{r2['ref']}.2",net="GND")]; b["labels"].append(dict(at=[60,30],net="VBIAS",dir="right"))
        net("+3V3",f"{r1['ref']}.1"); net("VBIAS",f"{r1['ref']}.2",f"{r2['ref']}.1",f"{c1['ref']}.1"); net("GND",f"{r2['ref']}.2",f"{c1['ref']}.2")
    blocks.append(b)
b_an=blocks[:]; blocks=[]
# ---- outputs -------------------------------------------------------------
for o,base in(("A",9),("B",10)):
    b=block(f"OUTPUT {o}","purple")
    for k,s in enumerate(SIG):
        y=k*12; j=f"J{base*10+k+1}"; n=f"OUT{o}_{s[0]}"; d=tvs([10,y+2]); b["parts"]+= [jack(j,s,[0,y]),d]
        b["wires"]+= [[f"{j}.1",f"{d['ref']}.2"],[f"{d['ref']}.2",[18,y]],[f"{j}.2",f"{d['ref']}.1"]]
        b["power"].append(dict(pin=f"{j}.2",net="GND")); b["labels"].append(dict(at=[18,y],net=n,dir="right"))
        net(n,f"{j}.1",f"{d['ref']}.2"); net("GND",f"{j}.2",f"{d['ref']}.1")
    blocks.append(b)
b_out=blocks[:]; blocks=[]
# ---- USB power entry -----------------------------------------------------
b=block("USB-C POWER ENTRY + DFU","red")
b["parts"]+= [dict(ref="J1",lib="Connector:USB_C_Receptacle_USB2.0_16P",value="USB-C",at=[0,0],fp="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",mpn="TYPE-C-31-M-12",fields={"LCSC":"C165948"}),
  dict(ref="F1",lib="Device:Polyfuse_Small",value="500mA",at=[34,-12],rot=90,fp="Fuse:Fuse_1206_3216Metric",mpn="JK-nSMD050-30",fields={"LCSC":"C720075"}),
  dict(ref="D100",lib="Device:D_Zener_Small",value="SMF5.0A",at=[44,-10],rot=270,fp="Diode_SMD:D_SOD-123F",mpn="SMF5.0A",fields={"LCSC":"C19077497"}),
  dict(ref="FB1",lib="Device:FerriteBead_Small",value="120R",at=[56,-12],rot=90,fp="Inductor_SMD:L_0603_1608Metric",mpn="BLM18PG121SN1D",fields={"LCSC":"C14709"}),
  dict(ref="U20",lib="Power_Protection:USBLC6-2SC6",value="USBLC6-2SC6",at=[46,8],text="below",fp="Package_TO_SOT_SMD:SOT-23-6",mpn="USBLC6-2SC6",fields={"LCSC":"C7519"})]
r1=res("5.1k",[22,12]); r2=res("5.1k",[30,12]); c1=cap("10uF",[66,-10]); c2=cap("10uF",[74,-10]); b["parts"]+= [r1,r2,c1,c2]
b["wires"]+= [["J1.A4","F1.1"],["F1.2","D100.1"],["D100.1","FB1.1"],["FB1.2",f"{c1['ref']}.1"],[f"{c1['ref']}.1",f"{c2['ref']}.1"],[f"{c1['ref']}.2",f"{c2['ref']}.2"],[f"{c2['ref']}.2",[84,-8]],
  ["J1.A5",[30,-8],f"{r2['ref']}.1"],["J1.B5",[22,-6],f"{r1['ref']}.1"],[f"{r1['ref']}.2",f"{r2['ref']}.2"],
  ["J1.A7",[16,-2],[16,0]],["J1.B7",[16,0]],["J1.A6",[18,2],[18,4]],["J1.B6",[18,4]]]
b["wires"]=b["wires"][:-4]
b["labels"]+= [dict(pin=f"J1.{p}",net=n,stub=2) for p,n in(("A7","USB_D-"),("B7","USB_D-"),("A6","USB_D+"),("B6","USB_D+"))]
# CC resistors live below the data labels: use labels for CC
b["wires"]=[w for w in b["wires"] if w[0] not in("J1.A5","J1.B5")]
b["parts"]=[p for p in b["parts"] if p["ref"] not in(r1["ref"],r2["ref"])]
r1["at"]=[74,14]; r2["at"]=[86,14]; b["parts"]+= [r1,r2]
b["wires"]+= [[f"{r1['ref']}.1",[60,8]],[f"{r2['ref']}.1",[70,8]]]
b["wires"]=[w for w in b["wires"] if w not in([f"{r1['ref']}.1",[60,8]],[f"{r2['ref']}.1",[70,8]])]
b["labels"]+= [dict(pin="J1.A5",net="CC1"),dict(pin="J1.B5",net="CC2"),dict(pin=f"{r1['ref']}.1",net="CC1"),dict(pin=f"{r2['ref']}.1",net="CC2")]
b["labels"]+= [dict(pin="U20.1",net="USB_D-"),dict(pin="U20.3",net="USB_D+"),dict(pin="U20.6",net="USB_D-") ,dict(pin="U20.4",net="USB_D+")]
b["wires"].append(["U20.5",[46,-6],[44,-6]]) if False else None
b["power"]+= [dict(pin="J1.A1",net="GND"),dict(pin="J1.SH",net="GND"),dict(pin="D100.2",net="GND"),dict(pin=f"{c1['ref']}.2",net="GND"),dict(pin=f"{c2['ref']}.1",net="+5V"),dict(pin="U20.2",net="GND"),dict(pin="U20.5",net="+5V"),dict(pin=f"{r1['ref']}.2",net="GND")]
b["nc"]+= ["J1.A8","J1.B8"]
net("-:VBUS",*[f"J1.{p}" for p in("A4","A9","B4","B9")],"F1.1"); net("-:VBUS_F","F1.2","D100.1","FB1.1"); net("+5V","FB1.2",f"{c1['ref']}.1",f"{c2['ref']}.1","U20.5")
net("GND",*[f"J1.{p}" for p in("A1","A12","B1","B12","SH")],"D100.2",f"{c1['ref']}.2",f"{c2['ref']}.2","U20.2",f"{r1['ref']}.2",f"{r2['ref']}.2")
net("CC1","J1.A5",f"{r1['ref']}.1"); net("CC2","J1.B5",f"{r2['ref']}.1"); net("USB_D-","J1.A7","J1.B7","U20.1","U20.6"); net("USB_D+","J1.A6","J1.B6","U20.3","U20.4")
blocks.append(b)
# ---- rails ---------------------------------------------------------------
b=block("RAILS: +5VA, -4VA, +3V3","red")
b["parts"]+= [dict(ref="FB2",lib="Device:FerriteBead_Small",value="120R",at=[0,-6],rot=90,fp="Inductor_SMD:L_0603_1608Metric",mpn="BLM18PG121SN1D",fields={"LCSC":"C14709"})]
ca=cap("10uF",[10,-4]); cb=cap("10uF",[18,-4]); b["parts"]+= [ca,cb]
b["wires"]+= [["FB2.2",f"{ca['ref']}.1"],[f"{ca['ref']}.1",f"{cb['ref']}.1"],[f"{ca['ref']}.2",f"{cb['ref']}.2"],["FB2.1",[-6,-6]]]
b["power"]+= [dict(at=[-6,-6],net="+5V"),dict(pin=f"{cb['ref']}.1",net=V),dict(pin=f"{ca['ref']}.2",net="GND")]
net("+5V","FB2.1"); net(V,"FB2.2",f"{ca['ref']}.1",f"{cb['ref']}.1"); net("GND",f"{ca['ref']}.2",f"{cb['ref']}.2")
b["parts"].append(dict(ref="U21",lib="Regulator_SwitchedCapacitor:LM27761",value="LM27761",at=[56,0],text="above",fp="Package_SON:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm",mpn="LM27761DSGR",fields={"LCSC":"C129351"}))
ci=cap("4.7uF",[36,-4]); cf=cap("1uF",[44,4],text="left"); cq=cap("4.7uF",[70,6]); r1=res("240k",[70,-4]); r2=res("100k",[78,0]); co=cap("2.2uF",[88,-4])
r1["at"]=[72,-4]; r2["at"]=[72,2]; cq["at"]=[64+2,10] ; co["at"]=[84,-4]
b["parts"]+= [ci,cf,cq,r1,r2,co]
b["wires"]+= [[f"{ci['ref']}.1","U21.1"],[[46,-6],[46,-4],"U21.6"],["U21.8",[44,0],f"{cf['ref']}.1"],["U21.7",f"{cf['ref']}.2"],
  ["U21.4",f"{r1['ref']}.1"],[f"{r1['ref']}.1",f"{co['ref']}.1"],[f"{co['ref']}.1",[96,-6]],
  ["U21.5",[68,-2],[68,-1],[72,-1]] if False else ["U21.5",f"{r1['ref']}.2"],[f"{r1['ref']}.2",[72,0]] ,["U21.3",[66,2],f"{cq['ref']}.1"],["U21.2","U21.9"]]
r2["at"]=[72,2]
b["wires"]=[w for w in b["wires"] if w!=[f"{r1['ref']}.2",[72,0]]]+[[f"{r1['ref']}.2",f"{r2['ref']}.1"]]
b["power"]+= [dict(pin=f"{ci['ref']}.1",net="+5V"),dict(pin=f"{ci['ref']}.2",net="GND"),dict(pin=f"{cq['ref']}.2",net="GND"),dict(pin=f"{r2['ref']}.2",net="GND"),dict(pin=f"{co['ref']}.2",net="GND"),dict(at=[96,-6],net=E_),dict(pin="U21.2",net="GND")]
net("+5V",f"{ci['ref']}.1","U21.1","U21.6"); net("GND",f"{ci['ref']}.2",f"{cq['ref']}.2",f"{r2['ref']}.2",f"{co['ref']}.2","U21.2","U21.9")
net("-:CP+","U21.8",f"{cf['ref']}.1"); net("-:CP-","U21.7",f"{cf['ref']}.2"); net("-:CPOUT","U21.3",f"{cq['ref']}.1"); net("-:NFB","U21.5",f"{r1['ref']}.2",f"{r2['ref']}.1"); net(E_,"U21.4",f"{r1['ref']}.1",f"{co['ref']}.1")
b["parts"].append(dict(ref="U22",lib="Regulator_Linear:AP2112K-3.3",value="AP2112K-3.3",at=[12,18],text="above",fp="Package_TO_SOT_SMD:SOT-23-5",mpn="AP2112K-3.3TRG1",fields={"LCSC":"C51118"}))
c1=cap("1uF",[-4,18],text="left"); c2=cap("4.7uF",[26,18]); b["parts"]+= [c1,c2]
b["wires"]+= [[f"{c1['ref']}.1","U22.1"],[[2,16],[2,18],"U22.3"],["U22.5",f"{c2['ref']}.1"]]
b["power"]+= [dict(pin=f"{c1['ref']}.1",net="+5V"),dict(pin=f"{c1['ref']}.2",net="GND"),dict(pin="U22.2",net="GND"),dict(pin=f"{c2['ref']}.1",net="+3V3"),dict(pin=f"{c2['ref']}.2",net="GND")]
net("+5V",f"{c1['ref']}.1","U22.1","U22.3"); net("+3V3","U22.5",f"{c2['ref']}.1"); net("GND",f"{c1['ref']}.2","U22.2",f"{c2['ref']}.2")
for k,(n) in enumerate((V,E_,"+3V3","GND")):
    x=36+k*16; t=f"TP{k+1}"; b["parts"].append(dict(ref=t,lib="Connector:TestPoint",value=n,at=[x,22],text="left",fp="TestPoint:TestPoint_Pad_D1.5mm",mpn="NONE")); net(n,f"{t}.1")
    if n in(E_,"GND"): b["power"].append(dict(pin=f"{t}.1",net=n))
    else: b["wires"].append([f"{t}.1",[x+4,22]]); b["power"].append(dict(at=[x+4,22],net=n))
blocks.append(b)
# ---- MCU -----------------------------------------------------------------
b=block("MCU: SYNC SLICER, MUX CONTROL, USB DFU","blue")
b["parts"].append(dict(ref="U10",lib="MCU_ST_STM32F0:STM32F072CBTx",value="STM32F072CBT6",at=[0,0],text="below",fp="Package_QFP:LQFP-48_7x7mm_P0.5mm",mpn="STM32F072CBT6",fields={"LCSC":"C81720"}))
PIN=json.load(open(os.path.join(HERE,"tools","pinmap.json")))
num={"NRST":"7","BOOT0":"44","PF0":"5","PF1":"6","PC13":"2","PC14":"3","PC15":"4","PB0":"18","PB1":"19","PB2":"20","PB3":"39","PB4":"40","PB5":"41","PB6":"42","PB7":"43","PB8":"45","PB9":"46","PB10":"21","PB11":"22","PB12":"25","PB13":"26","PB14":"27","PB15":"28","PA0":"10","PA1":"11","PA2":"12","PA3":"13","PA4":"14","PA5":"15","PA6":"16","PA7":"17","PA8":"29","PA9":"30","PA10":"31","PA11":"32","PA12":"33","PA13":"34","PA14":"37","PA15":"38"}
for p,n in num.items():
    if p in PIN: b["labels"].append(dict(pin=f"U10.{n}",net=PIN[p])); net(PIN[p],f"U10.{n}")
    else: b["nc"].append(f"U10.{n}")
b["wires"]+= [["U10.1",[-4,-34],[4,-34],"U10.36"],["U10.24",[-2,-34]],["U10.48",[0,-34]],["U10.9",[2,-34]],["U10.23",[0,34],[2,34],"U10.8"]]
b["power"]+= [dict(at=[0,-34],net="+3V3"),dict(at=[0,34],net="GND")]
net("+3V3",*[f"U10.{p}" for p in("1","24","48","9","36")]); net("GND",*[f"U10.{p}" for p in("23","35","47","8")])
bank(b,34,-20,[("100nF","+3V3")]*4+[("1uF","+3V3"),("4.7uF","+3V3")])
def pull(v,x,y,top,bot):  # vertical resistor: rail/label top, rail/label bottom
    r=res(v,[x,y]); b["parts"].append(r)
    for p,n in(("1",top),("2",bot)):
        (b["power"] if n in("+3V3","GND","+5V") else b["labels"]).append(dict(pin=f"{r['ref']}.{p}",net=n)); net(n,f"{r['ref']}.{p}")
def hpull(v,x,y,n):   # pull-up standing on a labelled line
    r=res(v,[x,y-2],text="left"); b["parts"].append(r); b["power"].append(dict(pin=f"{r['ref']}.1",net="+3V3")); net("+3V3",f"{r['ref']}.1"); net(n,f"{r['ref']}.2")
    b["wires"].append([f"{r['ref']}.2",[x+4,y]]); b["labels"].append(dict(at=[x+4,y],net=n,dir="right"))
hpull("10k",38,4,"VID_EN_N"); hpull("10k",64,4,"AUD_EN_N")
# reset cap, boot
c=cap("100nF",[38,20],text="left"); b["parts"].append(c); b["wires"].append([f"{c['ref']}.1",[42,18]]); b["labels"].append(dict(at=[42,18],net="NRST",dir="right")); b["power"].append(dict(pin=f"{c['ref']}.2",net="GND")); net("NRST",f"{c['ref']}.1"); net("GND",f"{c['ref']}.2")
b["parts"].append(dict(ref="SW1",lib="Switch:SW_Push",value="BOOT",at=[62,18],text="above",fp="Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",mpn="TS-1187A-B-A-B",fields={"LCSC":"C318884"}))
r=res("10k",[72,20]); b["parts"].append(r); b["wires"]+= [["SW1.2",f"{r['ref']}.1"],[f"{r['ref']}.1",[78,18]],["SW1.1",[56,18]]]; b["labels"].append(dict(at=[78,18],net="BOOT0",dir="right"))
b["power"]+= [dict(at=[56,18],net="+3V3"),dict(pin=f"{r['ref']}.2",net="GND")]; net("+3V3","SW1.1"); net("BOOT0","SW1.2",f"{r['ref']}.1"); net("GND",f"{r['ref']}.2")
blocks.append(b)
# ---- UI ------------------------------------------------------------------
b=block("STATUS LEDS AND SELECT BUTTON","yellow")
def led(x,y,n,r_ref,color="GREEN"):
    r=res("1k",[x,y],90); d=ref("LD"); g=color=="GREEN"
    b["parts"]+= [r,dict(ref=d,lib="Device:LED_Small",value=color,at=[x+12,y],rot=180,fp="LED_SMD:LED_0603_1608Metric",mpn="XL-1608UGC-04" if g else "KT-0603R",fields={"LCSC":"C965804" if g else "C2286"})]
    b["wires"].append([f"{r['ref']}.2",f"{d}.2"]); b["power"].append(dict(pin=f"{d}.1",net="GND"))
    if n=="+3V3": b["power"].append(dict(pin=f"{r['ref']}.1",net=n))
    else: b["labels"].append(dict(pin=f"{r['ref']}.1",net=n))
    net(n,f"{r['ref']}.1"); net(f"-:L{d}",f"{r['ref']}.2",f"{d}.2"); net("GND",f"{d}.1")
for i in range(8): led(0 if i<4 else 34,(i%4)*8,f"LED{i+1}",None)
led(68,0,"LED_MAN",None,"RED"); led(68,8,"+3V3",None)
b["parts"].append(dict(ref="SW2",lib="Switch:SW_Push",value="SELECT",at=[72,20],text="above",fp="Button_Switch_THT:SW_PUSH_6mm_H9.5mm",mpn="PTS645SH95-2 LFS",fields={"Manufacturer":"C&K"}))
b["labels"].append(dict(pin="SW2.1",net="BTN")); b["power"].append(dict(pin="SW2.2",net="GND")); net("BTN","SW2.1"); net("GND","SW2.2")
blocks.append(b)
b=block("EXT + SWD HEADERS, MOUNTING","brown")
b["parts"]+= [dict(ref="J2",lib="Connector_Generic:Conn_02x04_Odd_Even",value="EXT",at=[30,4],text="above",fp="Connector_PinHeader_2.54mm:PinHeader_2x04_P2.54mm_Vertical",mpn="PH2-08-UA",fields={"Manufacturer":"Adam Tech"}),
  dict(ref="J3",lib="Connector_Generic:Conn_01x05",value="SWD",at=[80,6],text="above",fp="Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",mpn="PZ254V-11-05P",fields={"LCSC":"C492404"})]
def ser(x,y,n,pin,xp):   # 1k series resistor horizontally in a header line
    r=res("1k",[x,y],90); b["parts"].append(r); left=xp>x
    a,z=("2","1") if left else ("1","2")
    b["wires"].append([f"{r['ref']}.{a}",pin]); b["labels"].append(dict(pin=f"{r['ref']}.{z}",net=n)); net(n,f"{r['ref']}.{z}"); net(f"-:X{pin}",f"{r['ref']}.{a}",pin)
b["power"]+= [dict(pin="J2.1",net="GND",stub=2,drop=-1) if False else dict(pin="J2.1",net="GND")]
b["power"]=[]
# header rows: left pins 1,3,5,7 at y=2,4,6,8 ; right pins 2,4,6,8
b["labels"]+= [dict(pin="J2.3",net="X_OVR",stub=2),dict(pin="J2.5",net="X_TX",stub=2),dict(pin="J2.2",net="X_A0"),dict(pin="J2.4",net="X_A1"),dict(pin="J2.6",net="X_A2"),dict(pin="J2.8",net="X_RX")]
b["wires"]+= [["J2.1",[4,2],[4,6]],["J2.7",[22,8],[22,12],[14,12]]]
b["power"]+= [dict(at=[4,6],net="GND"),dict(at=[14,12],net="+5V")]
net("GND","J2.1"); net("+5V","J2.7")
for n,p in(("X_OVR","3"),("X_TX","5"),("X_A0","2"),("X_A1","4"),("X_A2","6"),("X_RX","8")): net(n,f"J2.{p}")
for k,(n,m) in enumerate((("EXT_A0","X_A0"),("EXT_A1","X_A1"),("EXT_A2","X_A2"),("EXT_OVR_N","X_OVR"),("UART_TX","X_TX"),("UART_RX","X_RX"))):
    r=res("1k",[14+(k//3)*34,22+(k%3)*6],90); b["parts"].append(r); b["labels"]+= [dict(pin=f"{r['ref']}.1",net=n),dict(pin=f"{r['ref']}.2",net=m)]; net(n,f"{r['ref']}.1"); net(m,f"{r['ref']}.2")
b["power"]+= [dict(pin="J3.1",net="+3V3"),dict(pin="J3.3",net="GND",stub=8,drop=10)]; b["labels"]+= [dict(pin="J3.2",net="SWDIO"),dict(pin="J3.4",net="SWCLK"),dict(pin="J3.5",net="NRST")]
b["power"]=[p for p in b["power"] if p.get("pin")!="J3.3"]; b["wires"].append(["J3.3",[62,6],[62,12]]); b["power"].append(dict(at=[62,12],net="GND"))
net("+3V3","J3.1"); net("SWDIO","J3.2"); net("GND","J3.3"); net("SWCLK","J3.4"); net("NRST","J3.5")
hs=[]
for k in range(8):
    h=f"H{k+1}"; b["parts"].append(dict(ref=h,lib="Mechanical:MountingHole_Pad",value="M3",at=[4+k*9 - (k*9)%2,46],text="above",fp="MountingHole:MountingHole_3.2mm_M3_Pad_Via",mpn="NONE")); hs.append(h); net("GND",f"{h}.1")
for a,z in zip(hs,hs[1:]): b["wires"].append([f"{a}.1",f"{z}.1"])
b["power"].append(dict(pin="H1.1",net="GND"))
blocks.append(b)
b_dg=blocks
allb=b_in+b_an+b_out+b_dg
T=[b["title"] for b in allb]; I=[b["title"] for b in b_in]; A=[b["title"] for b in b_an]; O=[b["title"] for b in b_out]; D=[b["title"] for b in b_dg]
for b in allb:
    for k in("nc","flags","labels","power","wires"): b[k]=[x for x in b[k] if x is not None]
FLAGS=json.load(open(os.path.join(HERE,"tools","flags.json"))) if os.path.exists(os.path.join(HERE,"tools","flags.json")) else {}
for b in allb: b["flags"]=FLAGS.get(b["title"],[])
plan=dict(paper="A2",title="OpenSwitch 8:2 component / composite / audio switch",rev="A",comments=["Open hardware, CERN-OHL-P-2.0"],blocks=allb,
 netclasses=[dict(name="Power",color="red",nets=["+5V","+5VA","+3V3","VBUS"]),dict(name="Negative rail",color="blue",nets=["-4VA"]),
  dict(name="Video",color="green",nets=["IN*_Y","IN*_PB","IN*_PR","IN*_CV","OUT*_Y","OUT*_PB","OUT*_PR","OUT*_CV"]),dict(name="Audio",color="magenta",nets=["IN*_L","IN*_R","OUT*_L","OUT*_R"]),
  dict(name="Sync sense",color="orange",nets=["SNS*_Y","SNS*_CV","SYNC_*","VBIAS"]),dict(name="Control",color="purple",nets=["MUX_*","SNS_A*","*_EN_N"])],
 notes=["1. Video is DC coupled from input jack to output jack: 75R termination, mux, x2 driver, 75R source.",
  "2. Sync sense: each scanned Y / composite is AC coupled to VBIAS and sliced by the MCU comparators against its DAC.",
  "3. Pull-ups on VID_EN_N and AUD_EN_N keep all outputs muted until firmware runs.",
  "4. LM27761 output = -1.22 V x (1 + 240k/100k) = -4.15 V.",
  "5. 10pF DNP parts are optional peaking for 1080p; fit only after measuring frequency response.",
  "6. EXT: drive OVR low, then A0-A2 are inputs that force the channel. OVR high: A0-A2 report the active channel."])
INP=[b["title"] for b in b_in]
for b in allb:
    for l in b["labels"]:
        n=l["net"]
        if n.startswith(("IN","SNS")) and n.split("_")[0][-1].isdigit(): l["global"]=True
root=dict(plan,blocks=b_an+b_out+b_dg)
sub=dict(plan,paper="A3",title="OpenSwitch 8:2: input jacks, ESD, termination",blocks=b_in,rows=[INP[:4],INP[4:]],
 notes=["1. Every input: ESD at the jack, 75R (video) or 100k (audio) to ground, then to the muxes.","2. 1k taps on Y and composite feed the sync scanners without loading the live signal."],
 netclasses=[c for c in plan["netclasses"] if c["name"] in("Video","Audio","Sync sense")])
rf=os.path.join(HERE,"tools","rows.json")
if os.path.exists(rf): root["rows"]=json.load(open(rf))
def refs(bs): return {p["ref"] for b in bs for p in b["parts"]}
def write(name,plan_,bs):
    json.dump(plan_,open(os.path.join(HERE,name+".json"),"w"),indent=1); rs=refs(bs)
    with open(os.path.join(HERE,name+".net"),"w") as f:
        for n,p in nets.items():
            p=[x for x in dict.fromkeys(p) if x.split(".")[0] in rs]
            if p: f.write(("-" if n.startswith("-:") else n)+": "+" ".join(p)+"\n")
write("plan",root,root["blocks"]); write("plan_inputs",sub,b_in); write("expect_all",{},allb)
os.remove(os.path.join(HERE,"expect_all.json"))
print(len(refs(allb)),"parts",len(nets),"nets")
