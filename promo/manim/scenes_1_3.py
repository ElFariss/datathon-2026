from manimlib import *
import numpy as np
from theme import *


class RepoScanDemoFirst(Scene):
    """AKCodez/promo-video-skill adaptation: scan -> brand -> Demo First -> CTA."""
    def construct(self):
        repo = card(5.3, 2.7)
        repo.to_edge(LEFT, buff=0.8)
        title = text("ElFariss/datathon-2026", 29, INK, BOLD)
        sub = text("code • data • model artifacts • UI", 18, MUTED)
        files = VGroup(*[
            VGroup(icon_circle(sym, c, bg, 18), text(name, 18, INK, BOLD)).arrange(RIGHT,buff=0.18)
            for sym,name,c,bg in [
                ("</>","Next.js command center",BLUE,"#EFF6FF"),
                ("ƒ", "Forecast pipeline",VIOLET,"#F5F3FF"),
                ("↗", "A100 results",GREEN,"#F0FDF4"),
            ]
        ]).arrange(DOWN,aligned_edge=LEFT,buff=0.18)
        stack = VGroup(title,sub,files).arrange(DOWN,aligned_edge=LEFT,buff=0.18).move_to(repo).shift(0.12*RIGHT)
        scan = VGroup(repo,stack)

        brand = card(4.9,2.7).to_edge(RIGHT,buff=0.8)
        logo = text("PasarPulse",38,INK,BOLD)
        tagline = text("Food-price early warning",21,MUTED)
        swatches = VGroup(*[
            Circle(radius=0.16).set_fill(c,1).set_stroke(c,0)
            for c in (BLUE,CYAN,AMBER,RED,INK)
        ]).arrange(RIGHT,buff=0.13)
        brand_stack = VGroup(label("BRAND DISCOVERY",15,BLUE),logo,tagline,swatches).arrange(DOWN,aligned_edge=LEFT,buff=0.16).move_to(brand)
        self.play(FadeIn(scan, shift=0.25*RIGHT), run_time=0.65)
        self.play(ShowCreation(Line(repo.get_right(),brand.get_left()).set_stroke(BLUE,3)), FadeIn(brand), FadeIn(brand_stack), run_time=0.7)
        self.wait(0.5)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.35)

        h = scene_header("Demo first", "See pressure before it becomes surprise.",
                         "A national monitoring queue built from leakage-safe forecasts.", BLUE)
        h.to_edge(UP,buff=0.45).to_edge(LEFT,buff=0.75)
        self.play(FadeIn(h, shift=0.18*UP), run_time=0.55)
        mapg = indonesia_map(0.92).shift(0.15*DOWN)
        dots = map_risk_dots(0.92).shift(0.15*DOWN)
        self.play(LaggedStart(*[FadeIn(m, scale=0.95) for m in mapg], lag_ratio=0.08), run_time=0.8)
        self.play(LaggedStart(*[GrowFromCenter(d) for d in dots], lag_ratio=0.12), run_time=0.55)
        high = risk_badge("HIGH").move_to([4.7,-2.25,0])
        hint = text("Projected movement risk • not certainty",16,MUTED).next_to(high,LEFT,buff=0.2)
        self.play(FadeIn(hint),FadeIn(high), run_time=0.35)
        self.wait(0.55)

        self.play(*[FadeOut(m) for m in [h,mapg,dots,high,hint]], run_time=0.35)
        feat_title = scene_header("Three moves", "Map. Replay. Ask.", accent=VIOLET).to_edge(UP,buff=0.55).to_edge(LEFT,buff=0.75)
        self.play(FadeIn(feat_title),run_time=0.4)
        cards=[]
        specs=[
            ("01","Prioritize", "Rank urgent provinces by projected movement.", RED, [10,11,13,16,18,22]),
            ("02","Replay", "Move back through seven chronological origins.", BLUE, [12,14,13,15,17,19]),
            ("03","Ask AI", "Explain selected evidence and compare regions.", VIOLET, [8,10,9,12,11,14]),
        ]
        for num,name,desc,accent,vals in specs:
            c=card(3.7,3.4)
            n=pill(num,fg=accent,bg="#F8FAFC",size=16)
            t=text(name,28,INK,BOLD)
            if name=="Prioritize": d=text("Rank urgent provinces\nby projected movement.",16,MUTED)
            if name=="Replay": d=text("Move through seven\nchronological origins.",16,MUTED)
            if name=="Ask AI": d=text("Explain evidence and\ncompare regions.",16,MUTED)
            sp=sparkline(vals,2.55,0.7,accent)
            inner=VGroup(n,t,d,sp).arrange(DOWN,aligned_edge=LEFT,buff=0.18).move_to(c)
            cards.append(VGroup(c,inner))
        row=VGroup(*cards).arrange(RIGHT,buff=0.28).shift(0.35*DOWN)
        self.play(LaggedStart(*[FadeIn(c,shift=0.2*UP) for c in row],lag_ratio=0.18),run_time=0.95)
        self.wait(0.8)

        self.play(FadeOut(row),FadeOut(feat_title),run_time=0.35)
        proof = scene_header("Research-backed", "Built to be audited, not just admired.", accent=GREEN)
        proof.to_edge(UP,buff=0.6).to_edge(LEFT,buff=0.75)
        metrics=VGroup(
            metric_card("architectures","120","screened",VIOLET),
            metric_card("origins","7","chronological",BLUE),
            metric_card("7-day MAE","Rp3,275","LightGBM log-ratio",GREEN),
        ).arrange(RIGHT,buff=0.35).shift(0.15*DOWN)
        note=text("7- and 14-day horizons • Bawang Merah • Cabai Merah Keriting • Cabai Rawit Merah",17,MUTED)
        note.to_edge(DOWN,buff=0.55)
        self.play(FadeIn(proof),run_time=0.4)
        self.play(LaggedStart(*[FadeIn(m,shift=0.12*UP) for m in metrics],lag_ratio=0.15),run_time=0.8)
        self.play(FadeIn(note),run_time=0.3)
        self.wait(0.7)

        self.play(*[FadeOut(m) for m in [proof,metrics,note]],run_time=0.35)
        logo=text("PasarPulse",54,INK,BOLD)
        claim=text("From fragmented signals to an auditable forward-looking queue.",25,MUTED)
        cta=button("Explore the command center",3.6,primary=False)
        lock=pill("HISTORICAL REPLAY",fg=BLUE,bg="#EFF6FF",size=16)
        end=VGroup(lock,logo,claim,cta).arrange(DOWN,buff=0.25)
        self.play(FadeIn(lock,scale=0.9),Write(logo),run_time=0.75)
        self.play(FadeIn(claim),FadeIn(cta,shift=0.12*UP),run_time=0.5)
        self.wait(1.0)


class BeatSyncedSaaSFilm(Scene):
    """noamdorr/saas-product-demo-video adaptation: assets + vibe + beat-locked scene cuts."""
    def construct(self):
        hook=text("What changes next?",58,INK,BOLD)
        micro=text("Food-price intelligence • Indonesia",19,MUTED)
        lock=pill("7-DAY HORIZON",fg=BLUE,bg="#EFF6FF",size=16)
        intro=VGroup(lock,hook,micro).arrange(DOWN,buff=0.22)
        self.play(FadeIn(lock,scale=0.9),run_time=0.5)
        self.play(Write(hook),run_time=0.75)
        self.play(FadeIn(micro),run_time=0.5)
        self.wait(0.5)
        self.play(*[FadeOut(m) for m in intro],run_time=0.25)

        labels=[
            ("PIHPS",BLUE,[-4.8,1.7,0]),("BPS",GREEN,[-4.9,-0.1,0]),("ERA5",CYAN,[-4.5,-1.8,0]),
            ("Sentinel-2",VIOLET,[4.3,1.5,0]),("Calendar",AMBER,[4.7,-0.1,0]),("Graph",ROSE,[4.5,-1.7,0])
        ]
        nodes=VGroup()
        for name,c,pos in labels:
            p=pill(name,fg=c,bg=WHITE,size=18).move_to(pos)
            nodes.add(p)
        center=icon_circle("P",BLUE,"#EFF6FF",34).scale(1.3)
        lines=VGroup(*[Line(n.get_center(),center.get_center()).set_stroke(BORDER,2) for n in nodes])
        self.play(LaggedStart(*[FadeIn(n,scale=0.9) for n in nodes],lag_ratio=0.07),run_time=0.6)
        self.play(ShowCreation(lines),GrowFromCenter(center),run_time=0.65)
        self.play(VGroup(nodes,lines,center).animate.scale(1.32),run_time=0.5)
        self.wait(0.25)
        self.play(*[FadeOut(m) for m in [nodes,lines,center]],run_time=0.25)

        mapg=indonesia_map(1.0)
        dots=map_risk_dots(1.0)
        top=VGroup(pill("CABAI RAWIT MERAH",RED,"#FEF2F2",17),pill("RETAIL",INK,SOFT,17),pill("7 DAYS",BLUE,"#EFF6FF",17)).arrange(RIGHT,buff=0.15).to_edge(UP,buff=0.55)
        self.play(FadeIn(top,shift=0.12*DOWN),run_time=0.35)
        self.play(LaggedStart(*[FadeIn(m) for m in mapg],lag_ratio=0.06),run_time=0.6)
        self.play(LaggedStart(*[GrowFromCenter(d) for d in dots],lag_ratio=0.08),run_time=0.5)
        ring=Circle(radius=0.46).set_stroke(RED,width=4).move_to([-2.3,-1.02,0])
        self.play(ShowCreation(ring),run_time=0.4)
        self.play(VGroup(mapg,dots,ring).animate.scale(1.22).shift(0.4*UP),run_time=0.55)
        self.wait(0.25)

        self.play(FadeOut(top),FadeOut(ring),run_time=0.2)
        self.play(VGroup(mapg,dots).animate.scale(0.72).to_edge(LEFT,buff=0.65),run_time=0.45)
        box=card(5.45,4.5).to_edge(RIGHT,buff=0.6)
        hdr=VGroup(text("Jawa Timur",30,INK,BOLD),risk_badge("HIGH")).arrange(RIGHT,buff=0.2)
        desc=text("Cabai Rawit Merah • Retail • 7-day",17,MUTED)
        stats=VGroup(
            metric_card("current","Rp 51.4k","per kg",BLUE,width=1.6),
            metric_card("forecast","Rp 60.3k","per kg",RED,width=1.7),
            metric_card("change","+17.3%","projected",ORANGE,width=1.6),
        ).arrange(RIGHT,buff=0.12).scale(0.88)
        ev=VGroup(pill("PIHPS observation",BLUE,"#EFF6FF",15),pill("Calendar / BPS context",GREEN,"#F0FDF4",15)).arrange(DOWN,aligned_edge=LEFT,buff=0.12)
        inner=VGroup(hdr,desc,stats,divider(4.7),ev).arrange(DOWN,aligned_edge=LEFT,buff=0.18).move_to(box)
        self.play(FadeIn(box,shift=0.18*LEFT),FadeIn(inner),run_time=0.6)
        self.wait(0.5)

        self.play(*[FadeOut(m) for m in [box,inner,mapg,dots]],run_time=0.25)
        timeline=Line(5*LEFT,5*RIGHT).set_stroke(BORDER,4)
        ticks=VGroup(*[Circle(radius=0.09).set_fill(BLUE if i<6 else INK,1).set_stroke(WHITE,1).move_to([-4.5+i*1.5,0,0]) for i in range(7)])
        dates=VGroup(*[text(d,14,MUTED) for d in ["May 1","May 15","Jun 1","Jun 15","Jul 1","Jul 15","Jul 29"]])
        for t,d in zip(ticks,dates): d.next_to(t,DOWN,buff=0.22)
        origin=text("Chronological replay",37,INK,BOLD).shift(1.4*UP)
        self.play(ShowCreation(timeline),LaggedStart(*[GrowFromCenter(t) for t in ticks],lag_ratio=0.07),run_time=0.6)
        self.play(FadeIn(dates),FadeIn(origin),run_time=0.35)
        selector=Circle(radius=0.16).set_stroke(RED,4).move_to(ticks[-1])
        self.play(ShowCreation(selector),run_time=0.25)
        self.play(selector.animate.move_to(ticks[3]),run_time=0.75)
        reveal=pill("REVEAL FUTURE → EVALUATE ERROR",fg=VIOLET,bg="#F5F3FF",size=17).shift(1.25*DOWN)
        self.play(FadeIn(reveal,shift=0.1*UP),run_time=0.25)
        self.wait(0.35)

        self.play(*[FadeOut(m) for m in [timeline,ticks,dates,origin,selector,reveal]],run_time=0.25)
        word=text("PasarPulse",58,INK,BOLD)
        sub=text("Auditable forecasting for human decision makers.",23,MUTED)
        badges=VGroup(pill("120 architectures",VIOLET,"#F5F3FF",16),pill("7 origins",BLUE,"#EFF6FF",16),pill("2 horizons",GREEN,"#F0FDF4",16)).arrange(RIGHT,buff=0.15)
        end=VGroup(word,sub,badges).arrange(DOWN,buff=0.25)
        self.play(Write(word),run_time=0.65)
        self.play(FadeIn(sub),LaggedStart(*[FadeIn(b,shift=0.08*UP) for b in badges],lag_ratio=0.12),run_time=0.55)
        self.wait(0.8)


class URLToAdBrief(Scene):
    """remotion-ad-video-skill adaptation: explicit brief, bold hook, one dominant visual, low text density."""
    def construct(self):
        url=pill("github.com/ElFariss/datathon-2026",fg=BLUE,bg="#EFF6FF",size=20).shift(1.2*UP)
        arrow=Arrow(1.5*LEFT,1.5*RIGHT,buff=0.0).set_stroke(MUTED,3)
        brief=card(3.8,2.3)
        btitle=label("AD-BRIEF.JSON",16,VIOLET)
        lines=VGroup(
            text("goal: prioritize",17,INK,BOLD),
            text("route: demo-first",17,INK,BOLD),
            text("format: 16:9",17,INK,BOLD),
        ).arrange(DOWN,aligned_edge=LEFT,buff=0.12)
        bg=VGroup(btitle,lines).arrange(DOWN,aligned_edge=LEFT,buff=0.18).move_to(brief)
        group=VGroup(url,arrow,brief,bg).arrange(RIGHT,buff=0.55)
        self.play(FadeIn(url,scale=0.95),run_time=0.35)
        self.play(GrowArrow(arrow),FadeIn(brief,shift=0.15*LEFT),FadeIn(bg),run_time=0.55)
        self.wait(0.35)
        self.play(*[FadeOut(m) for m in [url,arrow,brief,bg]],run_time=0.2)

        hook=text("DON'T CHASE\nYESTERDAY'S PRICE.",58,INK,BOLD)
        hook.set_color_by_gradient(INK,RED)
        small=pill("EARLY WARNING",fg=RED,bg="#FEF2F2",size=18).next_to(hook,UP,buff=0.28)
        self.play(FadeIn(small,scale=0.9),run_time=0.25)
        self.play(Write(hook),run_time=0.7)
        self.wait(0.45)
        self.play(FadeOut(small),FadeOut(hook),run_time=0.2)

        mapg=indonesia_map(1.08)
        dots=map_risk_dots(1.08)
        self.play(FadeIn(mapg,scale=0.98),run_time=0.45)
        self.play(LaggedStart(*[GrowFromCenter(d) for d in dots],lag_ratio=0.08),run_time=0.45)
        alert=card(4.35,1.35).to_edge(RIGHT,buff=0.55).shift(1.85*DOWN)
        a1=VGroup(text("Jawa Timur",23,INK,BOLD),risk_badge("HIGH")).arrange(RIGHT,buff=0.18)
        a2=text("Cabai Rawit • +17.3% projected",17,MUTED)
        ai=VGroup(a1,a2).arrange(DOWN,aligned_edge=LEFT,buff=0.13).move_to(alert)
        self.play(FadeIn(alert,shift=0.15*UP),FadeIn(ai),run_time=0.4)
        self.wait(0.35)

        self.play(*[FadeOut(m) for m in [mapg,dots,alert,ai]],run_time=0.2)
        line1=text("RANK WHAT MATTERS NEXT.",52,INK,BOLD)
        line2=text("Then inspect the evidence.",24,MUTED)
        duo=VGroup(line1,line2).arrange(DOWN,buff=0.24)
        self.play(FadeIn(line1,shift=0.12*UP),run_time=0.4)
        self.play(FadeIn(line2),run_time=0.25)
        self.wait(0.35)
        self.play(FadeOut(duo),run_time=0.2)

        logo=text("PasarPulse",54,INK,BOLD)
        cta=pill("MAP • REPLAY • EVIDENCE • AI",fg=BLUE,bg="#EFF6FF",size=19)
        end=VGroup(logo,cta).arrange(DOWN,buff=0.28)
        self.play(Write(logo),run_time=0.5)
        self.play(FadeIn(cta,scale=0.95),run_time=0.3)
        self.wait(0.7)
