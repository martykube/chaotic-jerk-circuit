# Textbook-style drawings of the jerk board: inverter, rectifier and the whole circuit (simplified).
# Needs schemdraw (pip install schemdraw). Run from this folder: python make_circuits.py
# Every connection was checked against the KiCad netlist (circuit/kicad/jerk.kicad_sch).
import schemdraw, schemdraw.elements as elm
schemdraw.config(fontsize=13, bgcolor='white')

with schemdraw.Drawing(file='inverter.svg', show=False) as d:
    op=elm.Opamp(leads=True).anchor('center')
    elm.Line().left(0.5).at(op.in2); elm.Ground().right()
    elm.Line().left(1).at(op.in1); r1=elm.Resistor().left().label('R7\n10k'); elm.Dot(open=True).label('YM','left')
    elm.Line().up(1.5).at(op.in1)  # node up
    elm.Resistor().right().tox(op.out).label('R8\n10k')
    elm.Line().down().toy(op.out); elm.Dot()
    elm.Line().right(1).at(op.out); elm.Dot(open=True).label('Y = −YM','right')

with schemdraw.Drawing(file='rectifier.svg', show=False) as d:
    op=elm.Opamp(leads=True).anchor('center')
    elm.Line().left(0.5).at(op.in2); elm.Ground().right()
    elm.Line().left(1).at(op.in1); elm.Dot(); n=d.here
    elm.Resistor().left().label('R9 10k'); elm.Dot(open=True).label('X','left')
    elm.Line().up(1.4).at(n); elm.Dot(); top=d.here
    elm.Diode().right().tox(op.out).reverse().label('D1',loc='top')
    elm.Line().down().toy(op.out); elm.Dot(); o=d.here
    elm.Line().up(2.8).at(top); elm.Resistor().right().tox(op.out.x+1.6).label('R10 10k')
    elm.Line().down().toy(op.out); elm.Dot(); hw=d.here
    elm.Diode().left().at(hw).tox(op.out).label('D2',loc='bottom')
    elm.Line().right(1).at(hw); elm.Dot(open=True).label('HW = −max(X, 0)','right')

schemdraw.config(fontsize=12, bgcolor='white')
def integ(d, x0, y0, inputs, cap, name, src=None):
    op=elm.Opamp(leads=True).anchor('in1').at((x0,y0)).label(name,'center',fontsize=10)
    elm.Line().left(0.5).at(op.in2); elm.Ground().right()
    elm.Line().left(1.2).at(op.in1); elm.Dot(); bus=d.here
    elm.Line().up(1.5).at(bus); elm.Capacitor().right().tox(op.out).label(cap)
    elm.Line().down().toy(op.out)
    for k,(net,rl) in enumerate(inputs):
        y=bus.y-k*1.2
        if k: elm.Line().at((bus.x,bus.y-(k-1)*1.2)).to((bus.x,y)); elm.Dot().at((bus.x,y))
        if net is None:
            elm.Line().at(src).toy(bus.y); elm.Resistor().right().tox(bus.x).label(rl,fontsize=10)
        else:
            elm.Resistor().left().at((bus.x,y)).label(rl,fontsize=10); elm.Line().left(0.3); elm.Tag().left().label(net,fontsize=11)
    elm.Line().right(0.8).at(op.out); elm.Dot(); return d.here
def block(d, xy, text, inp, outp):
    b=elm.Ic(pins=[elm.IcPin(side='left'),elm.IcPin(side='right')],size=(2.6,1.2),label=text).at(xy).anchor('inL1')
    elm.Line().left(0.6).at(b.inL1); elm.Tag().left().label(inp,fontsize=11)
    elm.Line().right(0.8).at(b.inR1); elm.Dot(open=True).label(outp,'right',fontsize=11)
with schemdraw.Drawing(file='jerk-circuit.svg', show=False) as d:
    pZ=integ(d,0,0,[('Y','R1 100k'),('X','R2 100k'),('HW','R3 49.9k'),('VREF +2.5 V','R4 249k'),('Z','R/A (mux)')],'C1 47n','U1A')
    elm.Label().at(pZ).label('Z','bottom')
    pY=integ(d,8.0,0,[(None,'R5 100k')],'C2 47n','U1B',src=pZ)
    elm.Label().at(pY).label('YM','bottom')
    pX=integ(d,16.0,0,[(None,'R6 100k')],'C3 47n','U1C',src=pY)
    elm.Line().right(0.8).at(pX); elm.Dot(open=True).label('X','right')
    block(d,(7,-5),'inverter U1D','YM','Y = −YM')
    block(d,(17,-5),'rectifier U2A','X','HW = −max(X, 0)')
