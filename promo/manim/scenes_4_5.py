from manimlib import *
import numpy as np
from theme import *


class OpenScreenWalkthrough(Scene):
    """OpenScreen-inspired product walkthrough: cursor smoothing, zooms, clicks, annotations."""
    def construct(self):
        frame = browser_frame("PasarPulse — command center")
        frame.scale(0.96)
        self.play(FadeIn(frame, scale=0.98), run_time=0.45)
        mapg = indonesia_map(0.68).shift(0.25*DOWN)
        dots = map_risk_dots(0.68).shift(0.25*DOWN)
        map_layer = VGroup(mapg, dots)
        menu = button("☰", 0.62, False).scale(0.82).move_to([-5.15,2.55,0])
        logo = VGroup(text("PasarPulse",21,INK,BOLD), text("Food price early warning",12,MUTED)).arrange(DOWN,aligned_edge=LEFT,buff=0.04)
        logo.move_to([-3.85,2.55,0])
        date = pill("29 Jul 2026",fg=INK,bg=WHITE,size=14).move_to([2.85,2.55,0])
        search = card(2.55,0.52).move_to([4.55,2.55,0])
        search_t = text("Search location",14,MUTED).move_to(search).shift(0.18*LEFT)
        ask = button("Ask AI",1.35,primary=False).move_to([4.85,-2.55,0])
        ui = VGroup(map_layer,menu,logo,date,search,search_t,ask)
        self.play(LaggedStart(*[FadeIn(m) for m in ui], lag_ratio=0.05), run_time=0.7)

        cur = cursor().move_to([-0.1,-0.1,0])
        self.play(FadeIn(cur), run_time=0.2)
        self.wait(0.25)
        self.play(cur.animate.move_to(menu.get_center()), run_time=0.65)
        ring = click_ring(menu.get_center(), BLUE)
        self.play(ShowCreation(ring), run_time=0.18)
        self.play(FadeOut(ring), run_time=0.12)
        sidebar = card(4.25,5.35).move_to([-3.55,-0.1,0])
        sh = VGroup(text("Filters",20,INK,BOLD),pill("Cabai Rawit Merah",RED,"#FEF2F2",14),pill("Retail",INK,SOFT,14),pill("7 days",BLUE,"#EFF6FF",14)).arrange(DOWN,aligned_edge=LEFT,buff=0.16)
        al = VGroup(label("URGENT ALERTS",14,MUTED))
        rows=[]
        for i,(name,pct,level) in enumerate([
            ("Jawa Timur","+17.3%","HIGH"),("Sumatera Barat","+13.1%","ELEVATED"),("Sulawesi Selatan","+9.6%","WATCH")
        ]):
            r=card(3.55,0.75)
            left=VGroup(text(f"{i+1}",13,MUTED,BOLD),text(name,15,INK,BOLD)).arrange(RIGHT,buff=0.15)
            right=VGroup(text(pct,13,MUTED),risk_badge(level).scale(0.78)).arrange(RIGHT,buff=0.1)
            inner=VGroup(left,right).arrange(RIGHT,buff=0.35).move_to(r)
            rows.append(VGroup(r,inner))
        rowg=VGroup(*rows).arrange(DOWN,buff=0.12)
        sidebar_inner=VGroup(sh,divider(3.5),al,rowg).arrange(DOWN,aligned_edge=LEFT,buff=0.16).move_to(sidebar)
        self.play(FadeIn(sidebar,shift=0.35*RIGHT),FadeIn(sidebar_inner),run_time=0.45)
        self.wait(0.3)

        focus=SurroundingRectangle(rows[0],buff=0.08).set_stroke(RED,width=3).set_fill(RED,0)
        self.play(cur.animate.move_to(rows[0].get_center()),run_time=0.55)
        self.play(ShowCreation(focus),run_time=0.22)
        self.play(VGroup(frame,ui,sidebar,sidebar_inner,cur,focus).animate.scale(1.13).shift(0.6*RIGHT+0.15*UP),run_time=0.65)
        self.wait(0.25)
        ring2=click_ring(cur.get_center(),RED)
        self.play(ShowCreation(ring2),run_time=0.15)
        self.play(FadeOut(ring2),FadeOut(focus),FadeOut(sidebar),FadeOut(sidebar_inner),run_time=0.25)
        self.play(VGroup(frame,ui,cur).animate.scale(1/1.13).shift(-0.52*RIGHT-0.13*UP),run_time=0.55)

        region=card(4.15,2.25).move_to([3.6,-1.35,0])
        rh=VGroup(text("Jawa Timur",22,INK,BOLD),risk_badge("HIGH")).arrange(RIGHT,buff=0.15)
        rs=VGroup(
            metric_card("current","Rp51.4k","/kg",BLUE,width=1.15),
            metric_card("forecast","Rp60.3k","/kg",RED,width=1.15),
            metric_card("change","+17.3%","7d",ORANGE,width=1.15),
        ).arrange(RIGHT,buff=0.08).scale(0.83)
        rt=text("Target 05 Aug 2026 • evidence available",13,MUTED)
        ri=VGroup(rh,rs,rt).arrange(DOWN,aligned_edge=LEFT,buff=0.13).move_to(region)
        self.play(FadeIn(region,shift=0.15*UP),FadeIn(ri),run_time=0.4)
        ann=VGroup(Line([1.2,-0.35,0],[2.5,-0.9,0]).set_stroke(RED,2.5),text("Forecast card",16,RED,BOLD).move_to([0.55,-0.15,0]))
        self.play(ShowCreation(ann[0]),FadeIn(ann[1]),run_time=0.3)
        self.wait(0.4)
        self.play(FadeOut(ann),run_time=0.2)

        self.play(cur.animate.move_to(ask.get_center()),run_time=0.55)
        ring3=click_ring(ask.get_center(),VIOLET)
        self.play(ShowCreation(ring3),run_time=0.15)
        self.play(FadeOut(ring3),run_time=0.12)
        panel=card(4.25,5.35).to_edge(RIGHT,buff=0.75).shift(0.1*DOWN)
        ph=VGroup(text("PasarPulse AI",22,INK,BOLD),pill("Grounded in selected evidence",GREEN,"#F0FDF4",12)).arrange(DOWN,aligned_edge=LEFT,buff=0.08)
        q=card(3.65,0.75,fill="#F8FAFC").set_stroke(BORDER,1)
        qt=text("Why is Jawa Timur elevated?",14,INK,BOLD).move_to(q)
        ans=card(3.65,2.35,fill=WHITE)
        lines=VGroup(
            text("Projected price rises ~17% over 7 days.",13,INK,BOLD),
            text("Evidence: PIHPS observation + calendar/BPS.",13,MUTED),
            text("Model attribution: unavailable for this artifact.",13,MUTED),
        ).arrange(DOWN,aligned_edge=LEFT,buff=0.14).move_to(ans)
        pi=VGroup(ph,q,qt,ans,lines).arrange(DOWN,aligned_edge=LEFT,buff=0.13).move_to(panel)
        self.play(FadeIn(panel,shift=0.3*LEFT),FadeIn(pi),run_time=0.5)
        self.play(cur.animate.move_to([4.55,0.5,0]),run_time=0.3)
        self.wait(0.65)

        self.play(*[FadeOut(m) for m in [region,ri,panel,pi,cur]],run_time=0.25)
        self.play(ui.animate.scale(0.93),run_time=0.35)
        end=pill("Smooth zooms • cursor focus • evidence-first demo",fg=BLUE,bg="#EFF6FF",size=17).to_edge(DOWN,buff=0.32)
        self.play(FadeIn(end,shift=0.1*UP),run_time=0.3)
        self.wait(0.7)


class OriginalManimExplainer(Scene):
    """Original 3b1b-style explanatory concept: fragmented signals transform into an auditable queue."""
    def construct(self):
        title=scene_header("PasarPulse", "A price is a number. A warning is a system.",
                           "So what must happen between observation and action?", VIOLET)
        title.to_edge(UP,buff=0.55).to_edge(LEFT,buff=0.7)
        self.play(FadeIn(title,shift=0.12*UP),run_time=0.6)
        dots=VGroup()
        rng=np.random.default_rng(12)
        for i in range(34):
            x=float(rng.uniform(-5.3,5.3)); y=float(rng.uniform(-2.2,1.2));
            c=[BLUE,CYAN,GREEN,AMBER,VIOLET][i%5]
            d=Circle(radius=0.055+0.015*(i%3)).set_fill(c,0.75).set_stroke(c,0).move_to([x,y,0])
            dots.add(d)
        self.play(LaggedStart(*[GrowFromCenter(d) for d in dots],lag_ratio=0.02),run_time=0.8)
        self.wait(0.35)

        self.play(FadeOut(title),run_time=0.25)
        points=[]
        vals=[0.15,0.18,0.16,0.24,0.31,0.27,0.35,0.43,0.46,0.59,0.55,0.68]
        for i,v in enumerate(vals):
            x=-5.0+i*(10/11); y=-1.7+v*4.1
            points.append(np.array([x,y,0]))
        self.play(*[dots[i].animate.move_to(points[i]).set_fill(BLUE,1) for i in range(12)],
                  *[FadeOut(dots[i]) for i in range(12,len(dots))],run_time=0.75)
        graph=VGroup(*[Line(a,b).set_stroke(BLUE,3) for a,b in zip(points[:-1],points[1:])])
        self.play(ShowCreation(graph),run_time=0.55)
        ftitle=text("1. Build only from information available at the origin",31,INK,BOLD).to_edge(UP,buff=0.65)
        chips=VGroup(pill("price lags",BLUE,"#EFF6FF",16),pill("calendar",AMBER,"#FEF3C7",16),pill("production",GREEN,"#F0FDF4",16),pill("weather / satellite",CYAN,"#ECFEFF",16)).arrange(RIGHT,buff=0.15).to_edge(DOWN,buff=0.55)
        self.play(FadeIn(ftitle),LaggedStart(*[FadeIn(c,shift=0.08*UP) for c in chips],lag_ratio=0.08),run_time=0.45)
        self.wait(0.4)

        self.play(FadeOut(ftitle),FadeOut(chips),run_time=0.2)
        slices=VGroup()
        for x in np.linspace(-4.2,4.2,7):
            l=Line([x,-2.3,0],[x,2.25,0]).set_stroke(BORDER,1.3)
            slices.add(l)
        self.play(LaggedStart(*[ShowCreation(s) for s in slices],lag_ratio=0.08),run_time=0.55)
        origins=VGroup(*[pill(str(i+1),BLUE,"#EFF6FF",14).move_to([x,2.55,0]) for i,x in enumerate(np.linspace(-4.2,4.2,7))])
        self.play(LaggedStart(*[FadeIn(o,scale=0.9) for o in origins],lag_ratio=0.07),run_time=0.35)
        cap=text("2. Evaluate through seven chronological forecast origins",31,INK,BOLD).to_edge(UP,buff=0.35)
        self.play(FadeIn(cap),run_time=0.3)
        self.wait(0.45)

        self.play(*[FadeOut(m) for m in [graph,slices,origins,cap]],
                  *[FadeOut(dots[i]) for i in range(min(12,len(dots)))],run_time=0.3)
        mapg=indonesia_map(0.95)
        md=map_risk_dots(0.95)
        self.play(LaggedStart(*[FadeIn(m,scale=0.95) for m in mapg],lag_ratio=0.06),run_time=0.6)
        self.play(LaggedStart(*[GrowFromCenter(d) for d in md],lag_ratio=0.08),run_time=0.45)
        cap2=text("3. Turn forecasts into a prioritization surface",31,INK,BOLD).to_edge(UP,buff=0.5)
        self.play(FadeIn(cap2),run_time=0.3)
        self.play(VGroup(mapg,md).animate.scale(0.78).to_edge(LEFT,buff=0.6),run_time=0.45)
        queue=[]
        for rank,(place,pct,level) in enumerate([("Jawa Timur","+17.3%","HIGH"),("Sumatera Barat","+13.1%","ELEVATED"),("Sulawesi Selatan","+9.6%","WATCH")],1):
            c=card(4.65,0.95)
            num=pill(str(rank),INK,SOFT,14)
            name=text(place,17,INK,BOLD)
            val=text(pct,15,MUTED)
            rb=risk_badge(level).scale(0.82)
            inner=VGroup(num,name,val,rb).arrange(RIGHT,buff=0.2).move_to(c)
            queue.append(VGroup(c,inner))
        qg=VGroup(*queue).arrange(DOWN,buff=0.14).to_edge(RIGHT,buff=0.6).shift(0.15*DOWN)
        self.play(LaggedStart(*[FadeIn(q,shift=0.15*LEFT) for q in qg],lag_ratio=0.13),run_time=0.65)
        self.wait(0.5)

        self.play(*[FadeOut(m) for m in [mapg,md,qg,cap2]],run_time=0.3)
        eq_left=card(4.0,3.0)
        eq_mid=text("≠",64,RED,BOLD)
        eq_right=card(4.0,3.0)
        left_in=VGroup(label("FORECAST",16,BLUE),text("Rp 60.3k/kg",36,INK,BOLD),text("+17.3% projected",18,MUTED)).arrange(DOWN,buff=0.16).move_to(eq_left)
        right_in=VGroup(label("CERTAINTY",16,RED),text("100%",36,RED,BOLD),text("not claimed",18,MUTED)).arrange(DOWN,buff=0.16).move_to(eq_right)
        eq=VGroup(VGroup(eq_left,left_in),eq_mid,VGroup(eq_right,right_in)).arrange(RIGHT,buff=0.45)
        self.play(FadeIn(eq[0],shift=0.15*RIGHT),FadeIn(eq_mid),FadeIn(eq[2],shift=0.15*LEFT),run_time=0.55)
        note=text("Unavailable evidence stays unavailable. Future outcomes are revealed only in replay evaluation.",20,MUTED).to_edge(DOWN,buff=0.55)
        self.play(FadeIn(note),run_time=0.35)
        self.wait(0.55)

        self.play(FadeOut(eq),FadeOut(note),run_time=0.25)
        metrics=VGroup(
            metric_card("7-day","Rp3,275","MAE • LightGBM",GREEN),
            metric_card("architectures","120","screened",VIOLET),
            metric_card("origins","7","chronological",BLUE),
        ).arrange(RIGHT,buff=0.35).shift(0.35*UP)
        proof=text("Model performance is evidence. The dashboard is the decision interface.",28,INK,BOLD).to_edge(UP,buff=0.7)
        self.play(FadeIn(proof),LaggedStart(*[FadeIn(m,shift=0.12*UP) for m in metrics],lag_ratio=0.13),run_time=0.7)
        self.wait(0.5)
        self.play(FadeOut(metrics),run_time=0.25)
        final=text("PasarPulse",60,INK,BOLD)
        sub=text("Fragmented food-price data → auditable forward-looking monitoring queue",23,MUTED)
        badges=VGroup(pill("Map",BLUE,"#EFF6FF",16),pill("Replay",VIOLET,"#F5F3FF",16),pill("Evidence",GREEN,"#F0FDF4",16),pill("AI",CYAN,"#ECFEFF",16)).arrange(RIGHT,buff=0.15)
        self.play(Transform(proof,final),run_time=0.55)
        self.play(FadeIn(sub),LaggedStart(*[FadeIn(b,shift=0.08*UP) for b in badges],lag_ratio=0.08),run_time=0.45)
        self.wait(1.0)
