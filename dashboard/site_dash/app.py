"""CINÉMA 360 — version Dash complète du site.

Mêmes pages que le site statique (hall, salle, 16 dossiers, studio, jeux, projection, fiche film),
mêmes textes et même apparence (la feuille de style du site est réutilisée telle quelle). Toutes les
analyses sont calculées en Python côté serveur ; le navigateur n'affiche que le résultat.

Lancement (depuis la racine du dépôt) :
    python dashboard/site_dash/app.py            →  http://127.0.0.1:8051/
En production :
    DASH_SITE_BASE=/app/ gunicorn --chdir dashboard "site_dash.app:server" -b 127.0.0.1:8051
"""
from __future__ import annotations

import csv
import io
import math
import os
import sys
import traceback
from urllib.parse import parse_qs, quote

if __package__ in (None, ""):  # lancé comme script : python dashboard/site_dash/app.py
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    __package__ = "site_dash"

from dash import ALL, MATCH, Dash, Input, Output, Patch, State, ctx, dash_table, dcc, html, no_update
from dash.exceptions import PreventUpdate
from flask import send_from_directory

from .attractions import (DEFAULT_PROD, DUEL_STATS, MONTHS, MONTHS_S, N_QUIZ, duel_default, duel_rows, fit_model, quiz_end_message,
                          quiz_new_question, studio_result, verdict)
from .core import (ALL as FILMS, BASE, BY_ID, DEFAULT_FILTERS, FAM, FAMILIES, GRAPH_CONFIG, META, PAL, ROOT, TYP, TYPES, Y0, Y1, clean,
                   ctx_of, esc, f2, film_href, lg, median, money, nf, pct, spearman, ssum)
from .dossiers_c import ALGOS, CL
from .dossiers_e import (EX_COLS, REG_DEFAULT, RPRED_LABELS, RTARGET_LABELS, compare_fig, explorer_rows, sim_inputs, sim_label,
                         sim_predict)
from .registry import ACTS, DOSSIERS, ORDER, act_label, act_of
from .salle import VIEW, VIEWS, clusters, group_list, match, salle_figure, ticket

HERE = os.path.dirname(os.path.abspath(__file__))
SITE_URL = os.environ.get("SITE_URL", "")          # adresse du site statique (vide = même domaine, racine)
REPORT_URL = os.environ.get("REPORT_URL", "")      # adresse du rapport Dash
LOCAL = not os.environ.get("DASH_SITE_BASE")
SITE_HREF = SITE_URL or ("https://projetad.rayanemelzi.dev/" if LOCAL else "/")
REPORT_HREF = REPORT_URL or ("http://127.0.0.1:8050/" if LOCAL else "/rapport/")

app = Dash(__name__, url_base_pathname=BASE, suppress_callback_exceptions=True, assets_folder=os.path.join(HERE, "assets"),
           title="CINÉMA 360 · version Dash", update_title=None,
           external_stylesheets=["https://fonts.googleapis.com/css2?family=Limelight&family=Playfair+Display:ital,wght@0,500;0,700;1,500"
                                 "&family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600;9..40,700&family=DM+Mono:wght@400;500&display=swap",
                                 BASE + "_site/css/style.css"])
server = app.server


@server.route(BASE + "_site/<path:path>")
def _site_static(path):
    """La feuille de style du site est servie telle quelle : même apparence que le site statique."""
    return send_from_directory(os.path.join(ROOT, "site"), path)


app.index_string = app.index_string.replace("<head>", f"<head><script>window.SITE_DASH_BASE={BASE!r};</script>", 1)


# ======================================================================= utilitaires d'affichage
def raw(s, cls="raw"):
    """HTML calculé en Python (tableaux, légendes) inséré tel quel, comme innerHTML sur le site."""
    s = (s or "").replace("\n\n", "\n")
    return dcc.Markdown(f"<div>{s}</div>", dangerously_allow_html=True, className=cls, link_target=None)


def seg(group, opts, value, cls="", wrap="seg", multi=False, wid=None):
    """Boutons à bascule (comme les .seg / .chip / .place-pill du site). La valeur vit dans un dcc.Store."""
    vals = set(value) if multi else {value}
    out = []
    for o in opts:
        v, label = o[0], o[1]
        kids = [html.I(style=dict(background=o[2])), label] if len(o) > 2 else label
        out.append(html.Button(kids, id=dict(type="seg", g=group, v=str(v)), className=(cls + (" on" if str(v) in {str(x) for x in vals} else "")).strip(), n_clicks=0))
    return html.Div(out, className=wrap, id=wid) if wid else html.Div(out, className=wrap)


def kpis_block(k):
    if not k:
        return None
    return html.Div([html.Div([html.B(str(v), className="acc" if len(x) > 2 and x[2] else ""), html.Span(l)]) for x in k for v, l in [x[:2]]], className="d-kpis")


def graph(figure, tall=False, gid=None):
    kw = dict(id=gid) if gid else {}
    return dcc.Graph(figure=clean(figure), config=GRAPH_CONFIG, style=dict(height="100%", width="100%"), **kw)


def nav_link(label, href, key):
    return dcc.Link(label, href=href, id=f"nav-{key}", className="")


# ======================================================================= mise en page racine
def prog_menu():
    return [html.Div([html.Div([html.Span(act_label(a)), a["name"]], className="pm-h")] +
                     [dcc.Link([html.I(DOSSIERS[k]["num"]), DOSSIERS[k]["name"]], href=f"{BASE}d/{k}") for k in a["ds"]], className="pm-act") for a in ACTS]


def filters_panel():
    f = DEFAULT_FILTERS
    return html.Aside(id="filters", hidden=True, children=[
        html.Div([html.Div([html.Div("La billetterie", className="sec-k"), html.H3("Choisir les films projetés")]),
                  html.Button("✕", id="filters-close", className="x", title="Fermer")], className="f-head"),
        html.P("Les filtres s'appliquent partout : la salle, les actes, le studio et les jeux.", className="small"),
        html.Label(["Période ", html.Output(id="year-out")], className="fl"),
        dcc.RangeSlider(id="f-years", min=Y0, max=Y1, step=1, value=[f["y0"], f["y1"]], marks=None, allowCross=False, className="dslider",
                        tooltip=dict(placement="bottom", always_visible=False)),
        html.Label("Type de film", className="fl"),
        html.Div(id="f-type-box", children=seg("ftype", [("all", "Tous"), ("Original", "Originaux"), ("Franchise", "Franchises"), ("Adaptation JV", "Jeux vidéo")], "all")),
        html.Label(["Familles de genres ", html.Small("(aucune = toutes)")], className="fl"),
        html.Div(id="f-fams-box", children=seg("ffam", [(x["key"], x["label"], x["color"]) for x in FAMILIES], [], cls="chip", wrap="chips", multi=True)),
        html.Label(["Votes IMDb minimum ", html.Output(id="votes-out")], className="fl"),
        dcc.Slider(id="f-votes", min=0, max=500000, step=5000, value=0, marks=None, className="dslider"),
        html.Label("Langue originale", className="fl"),
        html.Div(id="f-lang-box", children=seg("flang", [("all", "Toutes"), ("en", "Anglais"), ("other", "Autres")], "all")),
        dcc.Checklist(id="f-opts", options=[dict(label=" Budget et recettes connus uniquement", value="money"), dict(label=" Dollars constants 2025 (inflation US)", value="infl")],
                      value=[], className="chk-list", labelClassName="chk"),
        html.Div(id="f-count", className="f-count"),
        html.Div([html.Button("Réinitialiser", id="f-reset", className="btn-ghost"), html.Button("Exporter en CSV ↓", id="f-export", className="btn-ghost")], className="row2"),
        dcc.Download(id="f-download"),
    ])


app.layout = html.Div([
    dcc.Location(id="url", refresh=False),
    dcc.Store(id="fstore", data=dict(DEFAULT_FILTERS)),
    dcc.Store(id="salle", data=dict(view="annee", color="family", hl=None, q="")),
    dcc.Store(id="P-profiles", data=dict(algo="kmeans", k=4, eps="0.5")),
    dcc.Store(id="P-regression", data=dict(REG_DEFAULT)),
    dcc.Store(id="prod", data=dict(DEFAULT_PROD)),
    dcc.Store(id="quiz", data=None),
    dcc.Store(id="duel", data=dict(a=None, b=None, pending="a")),
    dcc.Store(id="pres", data=0),
    dcc.Store(id="page-kind", data=None),
    html.Header(id="top", children=[
        dcc.Link(["CINÉMA", html.B("·"), "360"], href=BASE, className="logo", title="Retour au hall"),
        html.Nav(id="nav", children=[
            nav_link("Le hall", BASE, "hall"), nav_link("La salle", BASE + "salle", "salle"),
            html.Div([html.Button(["Le programme ", html.Span("▾", className="caret")], id="prog-btn", n_clicks=0),
                      html.Div(prog_menu(), id="prog-menu", hidden=True)], className="nav-prog"),
            nav_link("Le studio", BASE + "studio", "studio"), nav_link("Les jeux", BASE + "jeux/quiz", "jeux"),
            html.A("Le site ↗", href=SITE_HREF, className="nav-rapport", target="_blank", rel="noopener", title="Le site d'origine (HTML / JavaScript)"),
            html.A("Le rapport ↗", href=REPORT_HREF, className="nav-rapport", target="_blank", rel="noopener", title="Le rapport d'analyse interactif (application Dash)"),
        ]),
        html.Div(className="search", children=[
            dcc.Dropdown(id="search", options=[], value=None, placeholder="Un film, un réalisateur, une franchise…", searchable=True, clearable=True,
                         className="search-dd", optionHeight=44, maxHeight=380),
        ]),
        html.Button(["Filtres ", html.Span(id="filter-badge")], id="filters-btn", className="btn-ghost", n_clicks=0),
        dcc.Link("▶ Projection", href=BASE + "projection", className="btn-gold", id="present-btn"),
    ]),
    html.Main(id="views", children=html.Div(id="page")),
    filters_panel(),
    html.Div(className="grain"),
])


# ======================================================================= le hall
ICONS = dict(salle="🎟", studio="🎬", quiz="?", duel="⚔", proj="▶")


def page_hall():
    attr = [(BASE + "salle", "salle", "La salle", None), (BASE + "studio", "studio", "Le studio", "Produisez votre film : le modèle prédit son box-office."),
            (BASE + "jeux/quiz", "quiz", "Devine le box-office", "Six films, quatre réponses. Avez-vous l'instinct d'un producteur ?"),
            (BASE + "jeux/duel", "duel", "Le duel", "Deux films face à face, indicateur par indicateur."),
            (BASE + "projection", "proj", "La projection", "Le diaporama de soutenance, acte par acte.")]
    acts = [html.Li(dcc.Link([html.Span(a["n"], className="lb-n"), html.Span([html.B(a["name"]), html.Small(a["q"])], className="lb-t"),
                              html.Span(" · ".join(DOSSIERS[k]["name"] for k in a["ds"]), className="lb-d")], href=f"{BASE}d/{a['ds'][0]}", className="lb-row")) for a in ACTS]
    return html.Section(className="view", id="v-hall", children=[
        html.Div([html.Div(className="bulbs"), html.Div([html.Div(["Projet d'analyse de données · ", html.Span(id="hall-years")], className="marquee-k"),
                                                         html.H1("CINÉMA 360"), html.P("Le succès des films à l'ère du numérique")], className="marquee-in")], className="marquee"),
        html.Div(id="hall-kpis", className="hall-kpis"),
        html.Div([
            dcc.Link([html.Span("Avant-propos", className="hr-k"), html.B("Le projet →"),
                      html.Span("L'objectif, les 9 questions posées au départ et leurs réponses, et d'où viennent les données.", className="hr-s")], href=BASE + "d/projet", className="hall-rapport"),
            html.A([html.Span("Le rapport d'analyse · application Dash", className="hr-k"), html.B("Lire le rapport interactif →"),
                    html.Span("La méthode et les résultats, TP par TP : exploration et tests, clustering, réseau des acteurs, transformations de données. "
                              "Chaque section renvoie à la page correspondante du site.", className="hr-s")], href=REPORT_HREF, target="_blank", rel="noopener", className="hall-rapport"),
            html.A([html.Span("Version d'origine · HTML / JavaScript", className="hr-k"), html.B("Ouvrir le site d'origine →"),
                    html.Span("Cette application Dash reproduit le site page par page : mêmes dossiers, mêmes graphiques, même salle, mêmes jeux. "
                              "Ici, tout est calculé en Python côté serveur.", className="hr-s")], href=SITE_HREF, target="_blank", rel="noopener", className="hall-rapport"),
        ], className="hall-links"),
        html.Div([
            html.Div([html.Div("À l'affiche ce soir", className="lb-head"), html.Ol(acts, id="hall-acts"),
                      html.Div("Les actes suivent la vie d'un film : on le conçoit, il sort, il vit en ligne, puis on tire le bilan.", className="lb-foot")], className="letterboard"),
            html.Div(id="hall-attr", className="attractions", children=[
                dcc.Link([html.Span(ICONS[ic], className="attr-ic", style=dict(fontSize="22px", textAlign="center")),
                          html.Span([html.B(t), (html.Small("", id="hall-salle-sub") if ic == "salle" else html.Small(d))]), html.Span("→", className="attr-go")], href=h, className="attr")
                for h, ic, t, d in attr]),
        ], className="hall-grid"),
        html.Div([html.Div("Recettes de la sélection, par genre", className="sec-k"), html.Div(id="hall-stack", className="stackbar"),
                  html.Ul(id="hall-flows", className="flows"), html.P(id="hall-rev-note", className="small")], className="hall-rev"),
        html.Footer(id="hall-foot", className="hall-foot"),
    ])


@app.callback(Output("hall-years", "children"), Output("hall-kpis", "children"), Output("hall-stack", "children"), Output("hall-flows", "children"),
              Output("hall-rev-note", "children"), Output("hall-foot", "children"), Output("hall-salle-sub", "children"), Input("fstore", "data"))
def hall_update(f):
    cx = ctx_of(f)
    M = cx.M
    mm = [m for m in M if m["hasMoney"]]
    tot = ssum([cx.revenue(m) for m in mm])
    k = [[nf(len(M)), "films à l'affiche"], [money(tot), "de recettes cumulées"], [nf(sum(1 for m in M if m["type"] == "Franchise")), "franchises et suites"],
         [nf(sum(1 for m in M if m.get("is_vg"))), "adaptations de jeux vidéo"], ["6", "sources réelles"]]
    fam_rev = sorted([(fm, ssum([cx.revenue(m) for m in mm if m["fam"] == fm["key"]])) for fm in FAMILIES], key=lambda x: -x[1])
    stack = [html.I(style=dict(flex=str(v), background=fm["color"]), title=f"{fm['label']} · {money(v)}") for fm, v in fam_rev]
    flows = [html.Li(dcc.Link([html.I(style=dict(background=fm["color"])), html.Span(fm["label"]), html.B(money(v)), html.Small(pct(v / (tot or 1)))],
                              href=f"{BASE}salle?view=genre&color=family&hl={fm['key']}", style=dict(display="contents"))) for fm, v in fam_rev]
    note = (f"Recettes mondiales des {nf(len(mm))} films dont le budget et les recettes sont connus ({pct(len(mm) / (len(M) or 1))} de la sélection"
            f"{', en dollars 2025' if cx.infl else ''}). Les recettes ne sont pas des bénéfices : le budget n'inclut ni le marketing ni la part des exploitants.")
    foot = f"Sources : IMDb · Wikidata · Wikipédia (vues) · TweetAMovie · Netflix « What We Watched » · BLS / FRED (inflation). Base générée le {META.get('generated', '—')}."
    return (f"{cx.f['y0']} – {cx.f['y1']}", [html.Div([html.B(v), html.Span(l)]) for v, l in k], stack, flows, note, foot,
            f"{nf(len(M))} fauteuils, un par film. Réorganisez la salle par année, genre, recettes, note ou profil.")


# ======================================================================= la salle
def page_salle(st):
    v = VIEW[st.get("view") or "annee"]
    return html.Section(className="view", id="v-salle", children=[
        dcc.Graph(id="salle-graph", config=dict(displaylogo=False, scrollZoom=True, displayModeBar=True, modeBarButtonsToRemove=["lasso2d", "select2d", "autoScale2d"],
                                               toImageButtonOptions=dict(format="png", scale=2, filename="cinema360_salle")),
                  style=dict(position="absolute", inset="0", height="100%", width="100%")),
        html.Div([html.Div("Plan de salle", className="sec-k"), html.H2(v["title"], id="salle-title"), html.P(v["help"], id="salle-help")], className="salle-head"),
        html.Div([html.Div("Couleur des fauteuils", className="sec-k"),
                  seg("scolor", [("family", "Genre"), ("type", "Type"), ("cluster", "Profil")], st.get("color") or "family", wid="colorby"),
                  html.Ul(id="legend"),
                  html.P("Fauteuil cerclé d'or = franchise · losange = adaptation de jeu vidéo · molette pour zoomer, glisser pour se déplacer", className="small")],
                 className="salle-legend"),
        html.Div([html.Span("Placement", className="sec-k"), seg("sview", [(x["key"], x["label"]) for x in VIEWS], v["key"], cls="place-pill", wrap="", wid="placements")],
                 className="placements"),
        html.Aside(id="ticket", hidden=True),
    ])


@app.callback(Output("salle-graph", "figure"), Output("legend", "children"), Output("legend", "className"), Output("salle-title", "children"),
              Output("salle-help", "children"), Output("ticket", "children"), Output("ticket", "hidden"),
              Input("salle", "data"), Input("fstore", "data"), Input("P-profiles", "data"), Input("url", "pathname"))
def salle_update(st, f, prof, path):
    cx = ctx_of(f)
    view, color = st.get("view") or "annee", st.get("color") or "family"
    cl = clusters(prof)
    sel = None
    rel = (path or "")[len(BASE):] if (path or "").startswith(BASE) else ""
    if rel.startswith("film/"):
        try:
            sel = int(rel.split("/")[1])
        except ValueError:
            sel = None
    F, seats = salle_figure(cx, view, color, cl, highlight=st.get("hl"), q=st.get("q") or "", selected=sel)
    groups = group_list(color, cl)
    key = lambda m: m["type"] if color == "type" else (("c" + str(cl["byId"][m["id"]])) if m["id"] in cl["byId"] else "") if color == "cluster" else m["fam"]
    cnt: dict = {}
    for m in cx.M:
        cnt[key(m)] = cnt.get(key(m), 0) + 1
    hl = st.get("hl")
    legend = [html.Li([html.I(style=dict(background=g["color"])), g["label"], html.Span(nf(cnt.get(g["key"], 0)))], id=dict(type="seg", g="shl", v=g["key"]),
                      className="on" if hl == g["key"] else "", n_clicks=0) for g in groups]
    v = VIEW[view]
    title = v["title"]
    help_ = v["help"]
    if st.get("q"):
        n = sum(1 for m in cx.M if match(m, st["q"]))
        title = f"« {st['q']} »"
        help_ = f"{nf(n)} film(s) correspondent à la recherche : ils restent allumés, les autres s'éteignent. Choisissez un placement pour réorganiser la salle."
    m = BY_ID.get(sel) if sel else None
    tk = ticket(cx, m, seats.get(sel)) if m else None
    return clean(F), legend, "has-on" if hl else "", title, help_, tk, m is None


@app.callback(Output("url", "pathname", allow_duplicate=True), Output("url", "search", allow_duplicate=True), Input("salle-graph", "clickData"), prevent_initial_call=True)
def salle_click(cd):
    try:
        fid = cd["points"][0]["customdata"]
    except (TypeError, KeyError, IndexError):
        raise PreventUpdate
    if fid is None:
        raise PreventUpdate
    return f"{BASE}film/{fid}", ""


# ======================================================================= les dossiers
def ctrl_component(d, c, k, opts, cx):
    o = opts(cx) if callable(opts) else opts
    return dcc.Dropdown(id=f"{d['key']}-{c['i']}-{k}", options=[dict(label=lab, value=str(v)) for v, lab in o], value=str(o[0][0]) if o else None,
                        clearable=False, searchable=len(o) > 12, persistence=True, persistence_type="memory", className="ctrl-dd")


def params_card_body(d, P):
    if d["key"] == "profiles":
        algo = P.get("algo", "kmeans")
        return html.Div([
            seg("palgo", list(ALGOS.items()), algo, cls="chip", wrap="varpick"),
            html.Div([
                html.Label([html.Span(["Nombre de clusters k ", html.Output(P.get("k", 4), id="pk-out")]),
                            dcc.Slider(id="pk", min=2, max=8, step=1, value=int(P.get("k", 4)), marks=None, className="dslider")],
                           id="pk-box", style=dict(display="none" if algo == "dbscan" else "flex")),
                html.Label([html.Span(f"eps (rayon de voisinage, min_samples = {CL['dbscan']['min_samples']})"),
                            dcc.Dropdown(id="peps", options=[dict(label=e, value=e) for e in CL["dbscan"]["runs"]], value=str(P.get("eps", "0.5")), clearable=False,
                                         searchable=False, className="ctrl-dd")], id="peps-box", style=dict(display="flex" if algo == "dbscan" else "none")),
                html.Label([html.Span("\u00a0"), dcc.Link("Placer la salle par profil →", href=f"{BASE}salle?view=profils&color=cluster", className="ghost")]),
            ], className="sliders"),
        ])
    return html.Div([
        html.Div([html.Label([html.Span("Variable à expliquer"),
                              dcc.Dropdown(id="ry", options=[dict(label=l, value=k) for k, l in RTARGET_LABELS], value=P.get("y", "lr"), clearable=False, searchable=False,
                                           className="ctrl-dd")])], className="sliders"),
        seg("rx", RPRED_LABELS, P.get("x", REG_DEFAULT["x"]), cls="chip", wrap="varpick", multi=True),
    ])


def card(d, c, cx, P):
    key, i = d["key"], c["i"]
    head = [html.Div(f"{d['num']}.{i + 1:02d}", className="card-n"), html.H3(c["t"])]
    if c.get("sub"):
        head.append(html.P(raw(c["sub"], "rawi"), className="sub"))
    if c.get("read"):
        head.append(html.Div([html.B("Comment lire : "), raw(c["read"], "rawi")], className="read"))
    ctrls = [ctrl_component(d, c, k, opts, cx) for k, opts in c.get("ctrls", [])]
    kind = c.get("kind")
    is_html = c.get("html") or kind in ("params", "table")
    if kind == "params":
        body = params_card_body(d, P)
    elif kind == "table":
        body = html.Div([
            html.Div([dcc.Input(id="ex-q", placeholder="Filtrer par titre, réalisateur, franchise…", debounce=0.25, className="ex-q", persistence=True, persistence_type="memory"),
                      html.Span(id="ex-n", className="d-k")], style=dict(display="flex", gap="10px", alignItems="center", marginBottom="8px")),
            dash_table.DataTable(id="ex-table", columns=[dict(name=l, id=k, presentation="markdown") if k == "title" else dict(name=l, id=k, type="numeric" if k in (
                "year", "vote_average", "vote_count", "budget", "revenue", "roi", "popularity") else "text") for k, l in EX_COLS],
                data=[], sort_action="native", sort_by=[dict(column_id="vote_count", direction="desc")], page_size=40, row_selectable="multi", selected_rows=[],
                markdown_options=dict(link_target="_self"), style_as_list_view=True, css=[dict(selector=".dash-spreadsheet-menu", rule="display:none")],
                style_table=dict(maxHeight="560px", overflowY="auto"), style_header=dict(fontFamily="DM Mono, monospace", fontSize="10px", textTransform="uppercase",
                                                                                          letterSpacing=".1em", color=PAL["muted"], background=PAL["panel"], border="0",
                                                                                          borderBottom="1px solid #3d2026"),
                style_cell=dict(background="transparent", color=PAL["ink2"], fontFamily="DM Sans, sans-serif", fontSize="13px", border="0", borderBottom="1px solid #2b1519",
                                padding="6px 8px", textAlign="left", maxWidth="320px", overflow="hidden", textOverflow="ellipsis"),
                style_data_conditional=[dict(if_=dict(column_id=k), textAlign="right", fontFamily="DM Mono, monospace", fontSize="12px")
                                        for k in ("year", "vote_average", "vote_count", "budget", "revenue", "roi", "popularity")]
                + [dict(if_=dict(filter_query='{type} = "%s"' % t["key"], column_id="type"), color=t["color"]) for t in TYPES]),
        ])
    elif kind == "simulator":
        body = html.Div(id=f"{key}-{i}-body")
    else:
        body = html.Div(id=f"{key}-{i}-body", className="dloading")
    box_cls = "htmlbox" if is_html or kind == "simulator" else ("chart " + ("tall" if c.get("tall") else "")).strip()
    return html.Article([
        html.Div([html.Div(head), html.Div(ctrls, className="ctrls")], className="card-h"),
        html.Div(body, className=box_cls),
        html.Div(id=f"{key}-{i}-cap", className="insight", hidden=True),
    ], className="card" + (" w2" if c.get("w") == 2 else ""), id=f"card-{key}-{i}")


def page_dossier(key, f, Ps):
    d = DOSSIERS[key]
    cx = ctx_of(f)
    P = Ps.get(key) or {}
    a = act_of(key)
    i = ORDER.index(key)
    head = html.Div([html.Div(f"{act_label(a)} · {a['sub']}", className="acte-k"), html.H1(a["name"], className="acte-title"), html.P(a["q"], className="acte-q"),
                     html.Nav([dcc.Link([html.I(DOSSIERS[k]["num"]), DOSSIERS[k]["name"]], href=f"{BASE}d/{k}", className="on" if k == key else "") for k in a["ds"]],
                              className="acte-tabs")], className="acte-head")
    strip = [html.Div([html.Span(x["n"])] + [dcc.Link("", href=f"{BASE}d/{k}", className="on" if k == key else "", title=f"{DOSSIERS[k]['num']} · {DOSSIERS[k]['name']}")
                                             for k in x["ds"]], className="fs-act" + (" cur" if x is a else "")) for x in ACTS]
    body = [html.Div(id=f"{key}-dk", className="d-k"), html.H1(raw(d["title"], "rawi"), className="d-title"), html.P(raw(d["q"], "rawi"), className="d-q"),
            html.P(raw(d["intro"], "rawi"), className="d-intro"), html.Div(id=f"{key}-kpis")]
    if d.get("verdict"):
        vb = [html.Div("Verdict", className="d-verdict-k"), html.P(raw(d["verdict"], "rawi"))]
        if d.get("caution") is not False:
            vb.append(html.P([html.B("Corrélation ≠ causalité. "), raw(d.get("caution") or "Ces résultats décrivent des <i>associations</i> observées dans les données, pas des liens "
                                                                       "de cause à effet : un troisième facteur (budget marketing, studio, date de sortie…) peut expliquer les deux variables à la fois.", "rawi")],
                             className="d-caution"))
        body.append(html.Div(vb, className="d-verdict"))
    if d.get("warn"):
        body.append(html.Div(raw(d["warn"], "rawi"), className="warn"))
    body.append(html.Div([card(d, c, cx, P) for c in d["charts"]], className="cards"))
    prev, nxt = (ORDER[i - 1] if i > 0 else None), (ORDER[i + 1] if i + 1 < len(ORDER) else None)

    def lk(k, direction):
        if not k:
            return html.Span()
        return dcc.Link([html.Small("← Précédent" if direction == "prev" else "Suite du programme →"), html.B(DOSSIERS[k]["name"]),
                         html.Span(f"{act_label(act_of(k))} · {act_of(k)['name']}")], href=f"{BASE}d/{k}", className=f"an-{direction}")
    nav = [lk(prev, "prev"), lk(nxt, "next") if nxt else dcc.Link([html.Small("Fin du programme"), html.B("Retour au hall"), html.Span("Merci d'être venus")], href=BASE, className="an-next")]
    return html.Section(className="view opening", id="dossier", children=[
        html.Div(className="curtain l"), html.Div(className="curtain r"),
        html.Div(html.Div(strip, className="filmstrip"), className="acte-bar"),
        html.Div([head, html.Div(body, id="dossier-body"), html.Div(nav, className="acte-next")], className="acte-wrap"),
    ])


def render_card(d, c, f, vals, P):
    cx = ctx_of(f)
    try:
        out, cap = c["render"](cx, vals, P or {})
    except Exception as e:  # même comportement que le site : message à la place du graphique
        traceback.print_exc()
        return html.P(f"Graphique indisponible pour cette sélection ({esc(e)}).", className="sub"), "", True
    if isinstance(out, dict):
        body = graph(out)
    else:
        body = raw(out)
    return body, (raw(cap, "rawi") if cap else ""), not cap


def register_dossier_callbacks():
    for key, d in DOSSIERS.items():
        pstore = {"profiles": "P-profiles", "regression": "P-regression"}.get(key)
        kin = [Input("fstore", "data")] + ([Input(pstore, "data")] if pstore else [])

        def kpis_cb(f, P=None, _d=d):
            cx = ctx_of(f)
            k = _d["kpis"](cx, P or {}) if _d.get("params") else _d["kpis"](cx)
            return kpis_block(k), f"DOSSIER {_d['num']} / {len(DOSSIERS):02d} · {nf(len(cx.M))} FILMS DANS LA SÉLECTION"
        app.callback(Output(f"{key}-kpis", "children"), Output(f"{key}-dk", "children"), *kin)(kpis_cb)

        for c in d["charts"]:
            if "render" not in c:
                continue
            ks = [k for k, _ in c.get("ctrls", [])]
            ins = list(kin) + [Input(f"{key}-{c['i']}-{k}", "value") for k in ks]
            outs = [Output(f"{key}-{c['i']}-body", "children"), Output(f"{key}-{c['i']}-cap", "children"), Output(f"{key}-{c['i']}-cap", "hidden")]

            def cb(*args, _d=d, _c=c, _ks=ks, _p=bool(pstore)):
                f = args[0]
                P = args[1] if _p else {}
                vals = dict(zip(_ks, args[2 if _p else 1:]))
                return render_card(_d, _c, f, vals, P)
            app.callback(*outs, *ins)(cb)


register_dossier_callbacks()


# --- paramètres des dossiers Profils et Régression
@app.callback(Output("P-profiles", "data", allow_duplicate=True), Output("pk-out", "children"), Input("pk", "value"), prevent_initial_call=True)
def set_k(k):
    p = Patch()
    p["k"] = int(k)
    return p, str(k)


@app.callback(Output("P-profiles", "data", allow_duplicate=True), Input("peps", "value"), prevent_initial_call=True)
def set_eps(e):
    p = Patch()
    p["eps"] = e
    return p


@app.callback(Output("pk-box", "style"), Output("peps-box", "style"), Input("P-profiles", "data"))
def prof_boxes(P):
    db = (P or {}).get("algo") == "dbscan"
    return dict(display="none" if db else "flex"), dict(display="flex" if db else "none")


@app.callback(Output("P-regression", "data", allow_duplicate=True), Input("ry", "value"), prevent_initial_call=True)
def set_ry(y):
    p = Patch()
    p["y"] = y
    return p


# --- le simulateur de la régression
@app.callback(Output("regression-6-body", "children"), Output("regression-6-cap", "children"), Output("regression-6-cap", "hidden"),
              Input("fstore", "data"), Input("P-regression", "data"))
def sim_build(f, P):
    cx = ctx_of(f)
    r, ins = sim_inputs(cx, P or {})
    if not r:
        return "", "", True
    ctrls = []
    for s in ins:
        if s["binary"]:
            ctrls.append(dcc.Checklist(id=dict(type="sim", k=s["k"]), options=[dict(label=" " + s["label"], value=1)], value=[], className="chk-list", labelClassName="chk"))
        else:
            ctrls.append(html.Label([html.Span([s["label"] + " ", html.Output(sim_label(s["k"], s["value"]), id=dict(type="simout", k=s["k"]))]),
                                     dcc.Slider(id=dict(type="sim", k=s["k"]), min=s["lo"], max=s["hi"], step=(s["hi"] - s["lo"]) / 200, value=s["value"], marks=None,
                                                className="dslider", updatemode="drag")]))
    tgt = dict(RTARGET_LABELS)[(P or {}).get("y", "lr")]
    label = tgt[6:-1] if tgt.startswith("log10(") else tgt
    body = html.Div([html.Div(ctrls, className="sliders"),
                     html.Div([html.Div(f"{label} attendu(e)", className="d-k"), html.Div(id="sim-pred", className="predict"),
                               html.Div(f"± {f2(r['rmse'], 2)} (RMSE, échelle du modèle)", className="sub")])],
                    style=dict(display="grid", gridTemplateColumns="1fr 240px", gap="24px", alignItems="center"))
    return body, "Extrapoler hors de la plage observée n'a pas de sens : les curseurs sont bornés aux percentiles 2–98 %.", False


@app.callback(Output("sim-pred", "children"), Output(dict(type="simout", k=ALL), "children"), Input(dict(type="sim", k=ALL), "value"),
              State(dict(type="sim", k=ALL), "id"), State(dict(type="simout", k=ALL), "id"), State("fstore", "data"), State("P-regression", "data"))
def sim_update(values, ids, out_ids, f, P):
    cx = ctx_of(f)
    vals = {}
    for i, v in zip(ids, values):
        vals[i["k"]] = (1 if v else 0) if isinstance(v, list) else v
    res = sim_predict(cx, P or {}, vals)
    if not res:
        raise PreventUpdate
    return res[0], [sim_label(o["k"], vals.get(o["k"], 0)) for o in out_ids]


# --- l'explorateur
@app.callback(Output("ex-table", "data"), Output("ex-n", "children"), Input("fstore", "data"), Input("ex-q", "value"))
def ex_data(f, q):
    cx = ctx_of(f)
    rows = explorer_rows(cx)
    q = (q or "").strip().lower()
    if q:
        rows = [r for r in rows if q in r["title"].lower() or q in r["director"].lower() or q in r["collection"].lower()]
    for r in rows:
        r["title"] = f"[{r['title'].replace('[', '(').replace(']', ')')}]({BASE}film/{r['id']})"
        for k in ("budget", "revenue"):
            r[k] = round(r[k]) if r[k] else None
        r["vote_average"] = round(r["vote_average"], 1)
        r["popularity"] = round(r["popularity"]) if r["popularity"] else None
    return rows, f"{nf(len(rows))} FILMS"


@app.callback(Output("explorer-1-body", "children"), Output("explorer-1-cap", "children"), Output("explorer-1-cap", "hidden"),
              Input("fstore", "data"), Input("ex-table", "derived_virtual_selected_row_ids"), Input("ex-table", "selected_row_ids"))
def ex_compare(f, _vids, ids):
    cx = ctx_of(f)
    F, cap = compare_fig(cx, (ids or [])[-4:])
    return graph(F), raw(cap, "rawi"), False


# ======================================================================= le studio
def page_studio(prod, f):
    cx = ctx_of(f)
    r = fit_model(cx)
    if not r:
        return html.Section(className="view", id="v-studio", children=html.Div(html.P("Modèle non estimable pour cette sélection : élargissez les filtres.", className="small"), className="studio"))
    return html.Section(className="view", id="v-studio", children=html.Div([
        html.Div([html.Div("Le studio · simulateur", className="sec-k"), html.H1("Produisez votre film."),
                  html.P(["Choisissez ce qu'un producteur décide ", html.Em("avant"), f" la sortie. Un modèle de régression estimé sur {nf(r['n'])} films réels de {r['scope']} "
                          "prédit les recettes mondiales."], id="st-intro")], className="studio-intro"),
        html.Div([
            html.Div(html.Div(id="st-poster", className="poster"), className="poster-wrap"),
            html.Div([
                html.Label("Titre du film", className="fl"), dcc.Input(id="st-title", maxLength=40, placeholder="Sans titre", value=prod.get("title", ""), className="txt", debounce=False),
                html.Label("Genre", className="fl"), seg("sfam", [(x["key"], x["label"], x["color"]) for x in FAMILIES], prod["fam"], cls="chip", wrap="chips"),
                html.Label(["Budget de production ", html.Output(id="st-b-out")], className="fl"),
                dcc.Slider(id="st-b", min=lg(1e6), max=lg(4e8), step=0.01, value=lg(prod["budget"]), marks=None, className="dslider", updatemode="drag"),
                html.Div([html.Div([html.Label(["Durée ", html.Output(id="st-rt-out")], className="fl"),
                                    dcc.Slider(id="st-rt", min=80, max=180, step=1, value=prod["runtime"], marks=None, className="dslider", updatemode="drag")]),
                          html.Div([html.Label(["Année de sortie ", html.Output(id="st-yr-out")], className="fl"),
                                    dcc.Slider(id="st-yr", min=Y0, max=Y1, step=1, value=min(Y1, max(Y0, prod["year"])), marks=None, className="dslider", updatemode="drag")])],
                         className="two"),
                html.Label("Mois de sortie", className="fl"),
                seg("smonth", [(i + 1, MONTHS_S[i]) for i in range(12)], prod["month"], wrap="months"),
                dcc.Checklist(id="st-toggles", options=[dict(label=" Suite ou franchise", value="fr"), dict(label=" Adapté d'un jeu vidéo", value="vg")],
                              value=[k for k in ("fr", "vg") if prod.get(k)], className="toggles chk-list", labelClassName="chk"),
            ], className="studio-form"),
            html.Div(id="st-verdict", className="verdict"),
        ], className="studio-grid"),
        html.Div([html.Div([html.Div("Ce que dit le modèle, à budget égal", className="sec-k"), html.Ul(id="st-effects", className="effects")]),
                  html.Div([html.Div("De vrais films comparables", className="sec-k"), html.Ul(id="st-peers", className="sim")])], className="studio-more"),
        html.P(id="st-foot", className="small"),
        dcc.Store(id="st-local", data=dict(fam=prod["fam"], month=prod["month"])),
    ], className="studio"))


@app.callback(Output("st-poster", "children"), Output("st-poster", "style"), Output("st-verdict", "children"), Output("st-effects", "children"),
              Output("st-peers", "children"), Output("st-b-out", "children"), Output("st-rt-out", "children"), Output("st-yr-out", "children"),
              Output("st-foot", "children"), Output("prod", "data", allow_duplicate=True),
              Input("st-title", "value"), Input("st-b", "value"), Input("st-rt", "value"), Input("st-yr", "value"), Input("st-toggles", "value"),
              Input("st-local", "data"), State("prod", "data"), State("fstore", "data"), prevent_initial_call="initial_duplicate")
def studio_update(title, lb, rt, yr, tg, loc, prod, f):
    cx = ctx_of(f)
    prod = dict(prod or DEFAULT_PROD)
    prod.update(loc or {})
    prod.update(title=title or "", budget=round(10 ** float(lb) / 1e5) * 1e5, runtime=int(rt), year=int(yr), fr="fr" in (tg or []), vg="vg" in (tg or []))
    res = studio_result(cx, prod)
    if not res:
        raise PreventUpdate
    r = res["r"]
    fm = FAM[prod["fam"]]
    poster = [html.Div("Le retour tant attendu" if prod["fr"] else "Le jeu devient film" if prod["vg"] else "Un film original", className="p-tag"),
              html.Div(prod["title"] or "Sans titre", className="p-title"), html.Div(fm["label"], className="p-genre"),
              html.Div(f"Au cinéma en {MONTHS[prod['month'] - 1]} {prod['year']}", className="p-date"),
              html.Div(f"UNE PRODUCTION CINÉMA 360 · BUDGET {money(prod['budget']).upper()} · DURÉE {prod['runtime']} MIN · {'FRANCHISE' if prod['fr'] else 'ORIGINAL'}"
                       + (" · D'APRÈS LE JEU VIDÉO" if prod["vg"] else ""), className="p-credits")]
    ver = [html.Div("Recettes mondiales attendues", className="sec-k"), html.Div(money(res["rev"]), className="v-rev"),
           html.Div(f"fourchette {money(res['lo'])} – {money(res['hi'])}", className="v-range"),
           html.Div(res["v"], className=f"stamp {res['cls']} hit", **{"data-v": res["v"]}), html.P(res["txt"]),
           html.Div([html.Span("Multiplicateur attendu"), html.B("×" + f2(res["roi"], 2))], className="v-row"),
           html.Div([html.Span("Chance de dépasser ×2,5"), html.B(pct(res["p_win"]))], className="v-row"),
           html.Div(html.I(style=dict(width=f"{round(res['p_win'] * 100)}%")), className="meter")]
    eff = ([html.Li([html.B("Budget ×2"), f" → recettes ×{f2(res['budget_x2'], 2)}"])] if res["budget_x2"] else []) + \
        [html.Li([html.B(e["p"][1]), f" → recettes ×{f2(10 ** e['b'], 2)} ", html.Small("vs drame / romance" if e["p"][0].startswith("f_") else "")]) for e in res["eff"]]
    peers = [html.Li(dcc.Link(html.Button([m["title"], " ", html.Small(f"{m['year']} · {money(cx.budget(m))} → {money(cx.revenue(m))} · ×{f2(m['roi'], 1)}")]), href=film_href(m)))
             for m in res["peers"]] or [html.Li("Aucun film comparable dans la sélection.", className="small")]
    foot = [f"Régression linéaire (MCO) de log", html.Sub("10"), f"(recettes) sur le budget, la durée, l'année, le mois de sortie, le genre, franchise et jeu vidéo. "
            f"R² = {f2(r['r2'], 2)} : le modèle explique {pct(r['r2'])} des écarts de recettes entre films. Il décrit des associations observées, pas des effets causaux ; "
            "la fourchette couvre environ deux films sur trois."]
    p = Patch()
    for k in ("title", "budget", "runtime", "year", "fr", "vg", "fam", "month"):
        p[k] = prod[k]
    return (poster, {"--pc": fm["color"]}, ver, eff, peers, money(prod["budget"]), f"{prod['runtime']} min", str(prod["year"]), foot, p)


# ======================================================================= les jeux
def page_jeux(tab):
    tabs = html.Div([dcc.Link("Devine le box-office", href=BASE + "jeux/quiz", className="on" if tab == "quiz" else ""),
                     dcc.Link("Le duel", href=BASE + "jeux/duel", className="on" if tab == "duel" else "")], className="jeux-tabs")
    if tab == "duel":
        body = html.Div([html.Div(id="duel-body"),
                         html.Div([dcc.Dropdown(id="duel-a", options=[], placeholder="Changer le film de gauche…", className="search-dd duel-dd"),
                                   dcc.Dropdown(id="duel-b", options=[], placeholder="Changer le film de droite…", className="search-dd duel-dd")],
                                  style=dict(display="grid", gridTemplateColumns="1fr 1fr", gap="90px", marginTop="18px"))])
    else:
        body = html.Div(id="quiz-body")
    return html.Section(className="view", id="v-jeux", children=html.Div([html.Div([html.Div("Les jeux", className="sec-k"), tabs], className="jeux-head"),
                                                                       html.Div(body, id="jeux-body")], className="jeux"))


@app.callback(Output("quiz-body", "children"), Output("quiz", "data"), Input(dict(type="qbtn", a=ALL), "n_clicks"), Input("quiz-body", "id"),
              State("fstore", "data"), State("quiz", "data"))
def quiz_cb(clicks, _id, f, q):
    cx = ctx_of(f)
    fkey = repr(sorted((f or {}).items()))
    trig = ctx.triggered_id
    if not q or q.get("fkey") != fkey:
        q = dict(round=0, score=0, q=None, answered=False, pick=None, used=[], fkey=fkey)
    if isinstance(trig, dict) and ctx.triggered and ctx.triggered[0]["value"]:
        a = trig["a"]
        if a.startswith("opt") and q.get("q") and not q["answered"]:
            i = int(a[3:])
            q["answered"], q["pick"] = True, i
            m = BY_ID[q["q"]["film"]]
            if abs(q["q"]["opts"][i] - cx.revenue(m)) < 1e-6:
                q["score"] += 1
        elif a == "next":
            q.update(round=q["round"] + 1, q=None, answered=False, pick=None)
        elif a == "again":
            q.update(round=0, score=0, q=None, answered=False, pick=None, used=[])
    if q["round"] < N_QUIZ and not q.get("q"):
        nq = quiz_new_question(cx, set(q["used"]))
        if nq:
            q["q"] = nq
            q["used"].append(nq["film"])
    if not q.get("q") and q["round"] < N_QUIZ:
        return html.P("Pas assez de films avec des recettes connues dans la sélection : élargissez les filtres.", className="small"), q
    if q["round"] >= N_QUIZ:
        return html.Div([html.Div("Fin de la séance", className="sec-k"), html.Div([str(q["score"]), html.Small(f"/{N_QUIZ}")], className="score-big"),
                         html.P(quiz_end_message(q["score"])), html.Button("Rejouer", id=dict(type="qbtn", a="again"), className="btn-gold")], className="quiz-end"), q
    m = BY_ID[q["q"]["film"]]
    rev = cx.revenue(m)
    opts = q["q"]["opts"]
    cls = []
    for i, v in enumerate(opts):
        if not q["answered"]:
            cls.append("")
        else:
            cls.append("good" if abs(v - rev) < 1e-6 else "bad" if i == q["pick"] else "off")
    film = html.Div([html.Div(f"{m['year']} · {' / '.join(m['genres'][:3])}", className="sec-k"), html.H2(m["title"]),
                     html.P(["Réalisé par ", html.B(m.get("director") or "—")] + ([html.Br(), "avec " + ", ".join(m["cast"][:3])] if m["cast"] else [])),
                     html.Div([html.Span("Budget de production"), html.B(money(cx.budget(m)))], className="q-budget")]
                    + ([html.Div("Franchise · " + m["collection"], className="q-tag")] if m.get("collection") else []), className="q-film", style={"--pc": FAM[m["fam"]]["color"]})
    ask = [html.H3("Combien a-t-il rapporté dans le monde ?"),
           html.Div([html.Button(money(v), id=dict(type="qbtn", a=f"opt{i}"), className=cls[i], n_clicks=0) for i, v in enumerate(opts)], className="q-opts")]
    if q["answered"]:
        ok = abs(opts[q["pick"]] - rev) < 1e-6
        v0 = verdict(m["roi"], rev)[0]
        ask.append(html.Div([html.B("Bonne réponse !" if ok else "Raté.", className="ok" if ok else "ko"),
                             f" {m['title']} a rapporté ", html.B(money(rev)), f" pour un budget de {money(cx.budget(m))}, soit ", html.B("×" + f2(m["roi"], 1)), ". ",
                             "Un flop." if v0 == "FLOP" else "Un succès rentable." if m["roi"] >= 2.5 else "Rentabilité incertaine.",
                             html.Div([dcc.Link("Voir son fauteuil", href=film_href(m), className="btn-ghost"),
                                       html.Button("Question suivante →" if q["round"] + 1 < N_QUIZ else "Voir mon score", id=dict(type="qbtn", a="next"), className="btn-gold")],
                                      className="q-actions")], className="q-reveal"))
    prog = html.Div([html.I(className="done" if i < q["round"] else "cur" if i == q["round"] else "") for i in range(N_QUIZ)] +
                    [html.Span(f"Question {q['round'] + 1} / {N_QUIZ} · score {q['score']}")], className="quiz-progress")
    return html.Div([prog, html.Div([film, html.Div(ask, className="q-ask")], className="quiz-card")], className="quiz"), q


def film_search(q, n=7):
    q = (q or "").strip().lower()
    if len(q) < 2:
        return []
    res = sorted([m for m in FILMS if q in m["title"].lower()], key=lambda m: -m["vote_count"])[:n]
    return [dict(label=f"{m['title']} ({m['year']})", value=m["id"]) for m in res]


for side in ("a", "b"):
    @app.callback(Output(f"duel-{side}", "options"), Input(f"duel-{side}", "search_value"), State(f"duel-{side}", "value"))
    def duel_opts(sv, cur):
        opts = film_search(sv)
        if cur and cur in BY_ID and not any(o["value"] == cur for o in opts):
            opts.append(dict(label=BY_ID[cur]["title"], value=cur))
        if not opts:
            raise PreventUpdate
        return opts


@app.callback(Output("duel-body", "children"), Output("duel", "data"), Input("duel-a", "value"), Input("duel-b", "value"),
              State("fstore", "data"), State("duel", "data"))
def duel_cb(va, vb, f, d):
    cx = ctx_of(f)
    d = dict(d or {})
    trig = ctx.triggered_id
    if trig == "duel-a" and va:
        d["a"] = va
    if trig == "duel-b" and vb:
        d["b"] = vb
    da, db = duel_default(cx)
    d["a"] = d.get("a") or da
    d["b"] = d.get("b") or (db if db != d["a"] else da)
    A, B = BY_ID.get(d["a"]), BY_ID.get(d["b"])
    if not A or not B:
        return html.P("Choisissez deux films.", className="small"), d
    rows, sa, sb = duel_rows(cx, A, B)

    def crd(m, s, win):
        return html.Div([html.Div(f"{m['year']} · {FAM[m['fam']]['label']}", className="sec-k"), html.H2(m["title"]), html.P(m.get("director") or ""),
                         html.Div(str(s), className="d-score")] + ([html.Div("Vainqueur", className="d-crown")] if win else []) +
                        [dcc.Link("Voir son fauteuil", href=film_href(m), className="btn-ghost sm")], className="d-card" + (" winner" if win else ""), style={"--pc": FAM[m["fam"]]["color"]})
    rws = [html.Div([html.Div(r["va"], className="d-v l" + (" win" if r["wa"] else "")), html.Div(html.I(style=dict(width=f"{r['pa'] * 100:.0f}%")), className="d-bar l"),
                     html.Div(r["l"], className="d-lab"), html.Div(html.I(style=dict(width=f"{r['pb'] * 100:.0f}%")), className="d-bar r"),
                     html.Div(r["vb"], className="d-v r" + (" win" if r["wb"] else ""))], className="d-row") for r in rows]
    return html.Div([html.Div([crd(A, sa, sa > sb), html.Div("VS", className="d-vs"), crd(B, sb, sb > sa)], className="d-cards"), html.Div(rws, className="d-rows"),
                     html.P("Un point par indicateur gagné (le budget ne compte pas : dépenser plus n'est pas une victoire). Barres en échelle logarithmique, sauf la note. "
                            f"Montants {'en dollars constants 2025' if cx.infl else 'en dollars courants'}.", className="small")], className="duel"), d


# ======================================================================= la projection
SLIDES = [dict(cover=True), dict(intro="objectif"), dict(intro="donnees"), dict(intro="methode"), dict(act=0),
          dict(d="genres", c=1, h="Le paysage des genres bouge."), dict(d="franchises", c=0, h="L'ère des franchises."),
          dict(d="franchises", c=3, h="Les suites s'essoufflent-elles ?"), dict(d="gaming", c=0, h="Les adaptations de jeux vidéo."),
          dict(d="gaming", c=1, h="Game over… ou nouveau niveau ?"), dict(act=1), dict(d="boxoffice", c=0, h="Le budget ne fait pas tout."),
          dict(d="boxoffice", c=1, h="Une loterie très asymétrique."), dict(d="boxoffice", c=4, h="Ce qui va ensemble."), dict(d="popularity", c=0, h="Populaire ≠ apprécié."),
          dict(act=2), dict(d="social", c=0, h="Le buzz et le box-office."), dict(d="social", c=2, h="Le bouche-à-oreille."),
          dict(d="streaming", c=0, h="Le streaming remplace-t-il les salles ?"), dict(d="streaming", c=2, h="La seconde vie des films de salle."),
          dict(d="streaming", c=7, h="Le temps long du streaming."), dict(d="streaming", c=9, h="Deux succès différents."), dict(act=3),
          dict(d="exploration", c=3, h="Ce qui varie ensemble."), dict(d="profiles", c=1, h="Des familles de films ?"),
          dict(d="reseau", c=0, h="Le petit monde des têtes d'affiche."), dict(d="transfo", c=0, h="La carte des films."),
          dict(d="regression", c=1, h="Modéliser le succès."), dict(end=True)]
QUESTIONS = ["Un gros budget garantit-il le succès ?", "Quels genres réussissent, et auprès de qui ?", "Populaire veut-il dire apprécié ?",
             "Les franchises dominent-elles le cinéma ?", "Les stars font-elles le succès ?", "Les adaptations de jeux vidéo réussissent-elles ?",
             "Le buzz en ligne va-t-il avec le succès ?", "Les plateformes de streaming font-elles concurrence au cinéma ?", "Peut-on dégager des profils types de films ?"]


def _src(items):
    return html.Div([html.Div([html.B(n), html.Span(h), html.I(w)]) for n, h, w in items], className="p-src")


def intro_slide(k):
    big_t = dict(fontSize="clamp(44px,6vw,84px)")
    if k == "objectif":
        return html.Div([html.Div("Avant-propos · 1", className="p-actn"), html.H1("Notre point de départ.", className="p-acttitle", style=big_t),
                         html.P("Nous allons peu au cinéma et regardons surtout des films en streaming. D'où notre question : qu'est-ce qui est associé au succès d'un film "
                                "entre 2000 et 2025, et les plateformes font-elles concurrence aux salles ?", className="p-sub"),
                         html.Div([html.Div([html.B("Succès commercial"), html.Span("les recettes mondiales")]), html.Div([html.B("Succès critique"), html.Span("la note IMDb")]),
                                   html.Div([html.B("Attention"), html.Span("vues Wikipédia, tweets, heures sur Netflix")])], className="p-grid3"),
                         html.Div([html.Div("Les questions posées au départ", className="sec-k"), html.Ol([html.Li(q) for q in QUESTIONS])], className="p-qs")], className="p-intro")
    if k == "donnees":
        return html.Div([html.Div("Avant-propos · 2", className="p-actn"), html.H1("D'où viennent les données.", className="p-acttitle", style=big_t),
                         html.P(["Six sources publiques et gratuites, sans clé d'API, assemblées par un script Python (", html.Code("scripts/build_real_data.py"),
                                 ") et rattachées par l'identifiant IMDb."], className="p-sub"),
                         _src([("IMDb", "fichiers officiels : titre, année, genres, durée, note, votes", f"Base centrale : {nf(len(FILMS))} films de 2000 à 2025 avec au moins 20 000 votes, pour des notes fiables."),
                               ("Wikidata", "requêtes SPARQL par lots de 150 films", "Budget et recettes en dollars, date de sortie, réalisateur, acteurs, franchise, adaptation de jeu vidéo."),
                               ("Wikipédia", "API Wikimedia Pageviews", "Vues de l'article : l'attention du public, mois par mois et autour de la sortie."),
                               ("TweetAMovie", "jeu de données Mendeley", "368 726 tweets avec leur sentiment, pour mesurer le buzz."),
                               ("Netflix", "rapports « What We Watched »", "Heures vues par film et par semestre : le succès en streaming."),
                               ("BLS / FRED", "indice des prix CPI-U", "Pour comparer les recettes en dollars constants.")])], className="p-intro")
    return html.Div([html.Div("Avant-propos · 3", className="p-actn"), html.H1("La méthode.", className="p-acttitle", style=big_t),
                     html.P("Toutes les analyses sont calculées en Python, avec les outils du cours ; cette application Dash les met en scène.", className="p-sub"),
                     _src([("Exploration", "pandas, SciPy", "Nettoyage, distributions, test de Shapiro-Wilk, corrélations de Pearson et de Spearman, p-values."),
                           ("Clustering", "scikit-learn", "K-means, Gaussian Mixture, DBSCAN, normalisation, silhouette."),
                           ("Réseau", "networkx, Gephi", "Réseau des co-vedettes, centralités, petit monde, communautés de Louvain."),
                           ("Transformations", "scikit-learn, numpy", "ACP, t-SNE, similarité cosinus et graphe de films."),
                           ("Restitution", "Dash, Plotly", "Cette application, le site d'origine et un rapport interactif Dash qui reprend la méthode TP par TP."),
                           ("Précaution", "corrélation ≠ causalité", "Nos résultats sont des associations : facteurs de confusion, causalité inverse et biais de sélection sont possibles.")])],
                    className="p-intro")


def page_projection():
    return html.Section(id="present", children=[
        html.Div([html.Div(["CINÉMA", html.B("·"), "360"], className="logo"), html.Div(id="p-count", className="p-count"),
                  dcc.Link("Quitter ✕", href=BASE, className="btn-ghost", id="p-close")], className="p-top"),
        html.Div(id="p-slide"),
        html.Div([html.Button("← Précédent", id="p-prev", className="btn-ghost", n_clicks=0), html.Div(id="p-strip"),
                  html.Button("Suivant →", id="p-next", className="btn-ghost", n_clicks=0)], className="p-bottom"),
    ], style=dict(display="flex"))


@app.callback(Output("pres", "data"), Input("p-prev", "n_clicks"), Input("p-next", "n_clicks"), Input(dict(type="pdot", k=ALL), "n_clicks"), State("pres", "data"),
              prevent_initial_call=True)
def pres_nav(_p, _n, _d, i):
    t = ctx.triggered_id
    if not ctx.triggered or not ctx.triggered[0]["value"]:
        raise PreventUpdate
    i = i or 0
    if t == "p-prev":
        i -= 1
    elif t == "p-next":
        i += 1
    elif isinstance(t, dict):
        i = t["k"]
    return max(0, min(len(SLIDES) - 1, i))


@app.callback(Output("p-slide", "children"), Output("p-slide", "className"), Output("p-count", "children"), Output("p-strip", "children"),
              Input("pres", "data"), Input("fstore", "data"))
def pres_render(i, f):
    i = i or 0
    s = SLIDES[i]
    cx = ctx_of(f)

    def act_idx(k):
        a = 0
        for j in range(k + 1):
            if "act" in SLIDES[j]:
                a = SLIDES[j]["act"]
        return a
    count = ("Générique" if s.get("cover") else "Fin" if s.get("end") else f"Avant-propos · {i + 1:02d} / {len(SLIDES)}" if s.get("intro")
             else f"{act_label(ACTS[act_idx(i)])} · {i + 1:02d} / {len(SLIDES)}")
    strip = [html.Button(id=dict(type="pdot", k=k), className=("on " if k == i else "") + ("act" if "act" in x else ""), n_clicks=0, title=f"Diapositive {k + 1}") for k, x in enumerate(SLIDES)]
    cover = bool(s.get("cover") or s.get("end") or "act" in s or s.get("intro"))
    M = cx.M
    if s.get("cover"):
        box = html.Div([html.Div(f"Projet d'analyse de données · {cx.f['y0']} – {cx.f['y1']}", className="sec-k"), html.H1("CINÉMA 360", className="p-logo"),
                        html.P("Le succès des films à l'ère du numérique", className="p-sub"),
                        html.Div([html.Div([html.B(nf(len(M))), html.Span("films")]), html.Div([html.B("4"), html.Span("actes")]),
                                  html.Div([html.B(str(len(DOSSIERS))), html.Span("dossiers")]), html.Div([html.B("6"), html.Span("sources réelles")])], className="p-kpis")])
    elif s.get("intro"):
        box = intro_slide(s["intro"])
    elif "act" in s:
        a = ACTS[s["act"]]
        box = html.Div([html.Div(act_label(a), className="p-actn"), html.H1(a["name"], className="p-acttitle"), html.P(a["q"], className="p-sub"),
                        html.Div([html.Span(DOSSIERS[k]["name"]) for k in a["ds"]], className="p-actds")])
    elif s.get("end"):
        mm = [m for m in M if m["hasMoney"]]
        pm = [m for m in M if m.get("popularity")]
        rs = spearman([cx.budget(m) for m in mm], [cx.revenue(m) for m in mm])
        rp = spearman([m["popularity"] for m in pm], [m["vote_average"] for m in pm])
        frs = ssum([cx.revenue(m) for m in mm if m.get("collection")]) / (ssum([cx.revenue(m) for m in mm]) or 1)
        vg = [m["vote_average"] for m in M if m.get("is_vg")]
        ot = [m["vote_average"] for m in M if not m.get("is_vg")]
        box = html.Div([html.Div("Générique de fin", className="p-actn"), html.H1("Ce qu'il faut retenir.", className="p-acttitle", style=dict(fontSize="64px")),
                        html.Ul([html.Li(["Budget et recettes sont fortement associés (ρ = ", f2(rs, 2), "), mais la ", html.B("rentabilité"), " est très dispersée."]),
                                 html.Li(f"L'attention en ligne (vues Wikipédia) et la note IMDb : ρ = {f2(rp, 2)}."),
                                 html.Li(["Les franchises captent ", html.B(pct(frs), className="gold"), " des recettes."]),
                                 html.Li(f"Adaptations de jeux vidéo : {nf(len(vg))} films, note médiane {f2(median(vg), 1)} contre {f2(median(ot), 1)} pour les autres."),
                                 html.Li("Attention en ligne et succès vont ensemble, sans que l'on puisse parler de causalité."),
                                 html.Li("Le streaming mesure un autre succès, largement porté par des films absents des salles.")], className="p-end"),
                        html.P("Sources : IMDb · Wikidata · Wikipédia · TweetAMovie · Netflix · BLS / FRED", className="sec-k")], style=dict(maxWidth="1000px", textAlign="left"))
    else:
        d = DOSSIERS[s["d"]]
        c = d["charts"][s["c"]]
        P = {}
        vals = {}
        for k, opts in c.get("ctrls", []):
            o = opts(cx) if callable(opts) else opts
            vals[k] = str(o[0][0])
        out, cap = c["render"](cx, vals, P)
        chart = graph(out) if isinstance(out, dict) else html.Div(raw(out), className="htmlbox", style=dict(overflow="auto", maxHeight="100%"))
        a = act_of(s["d"])
        box = [html.Div([html.Div(f"{act_label(a)} · {d['name']}", className="sec-k"), html.H2(s["h"]), html.Div(raw(d["q"], "rawi"), className="p-q"),
                         html.Div(raw(cap or c.get("sub") or "", "rawi"), className="p-ins")], className="p-text"),
               html.Div(chart, className="p-chart", id="p-chart")]
    return box, "cover" if cover else "", count, strip


# ======================================================================= routage
NAV_KEYS = ["hall", "salle", "studio", "jeux"]


@app.callback(Output("page", "children"), Output("page-kind", "data"), *[Output(f"nav-{k}", "className") for k in NAV_KEYS], Output("prog-btn", "className"),
              Output("salle", "data", allow_duplicate=True), Output("duel", "data", allow_duplicate=True), Output("pres", "data", allow_duplicate=True),
              Input("url", "pathname"), Input("url", "search"),
              State("fstore", "data"), State("salle", "data"), State("P-profiles", "data"), State("P-regression", "data"), State("prod", "data"), State("page-kind", "data"),
              prevent_initial_call="initial_duplicate")
def route(path, search, f, st, pp, pr, prod, kind):
    path = path or BASE
    rel = path[len(BASE):] if path.startswith(BASE) else path.lstrip("/")
    parts = [p for p in rel.split("/") if p]
    qs = {k: v[0] for k, v in parse_qs((search or "").lstrip("?")).items()}
    salle_patch, duel_patch, pres_patch = no_update, no_update, no_update
    nav = dict(hall="", salle="", studio="", jeux="")
    prog = ""
    v = parts[0] if parts else "hall"
    if v in ("salle", "film"):
        new = dict(st or {})
        changed = False
        for k in ("view", "color", "hl"):
            if k in qs:
                new[k] = qs[k]
                changed = True
        if v == "salle":
            q = qs.get("q", "")
            if new.get("q") != q:
                new["q"] = q
                changed = True
        if changed:
            salle_patch = new
        nav["salle"] = "on"
        page = no_update if kind == "salle" else page_salle(new)
        k2 = "salle"
    elif v == "d" and len(parts) > 1 and parts[1] in DOSSIERS:
        page, k2 = page_dossier(parts[1], f, {"profiles": pp, "regression": pr}), "d/" + parts[1]
        prog = "on"
    elif v == "studio":
        page, k2 = page_studio(prod or DEFAULT_PROD, f), "studio"
        nav["studio"] = "on"
    elif v == "jeux":
        tab = "duel" if len(parts) > 1 and parts[1] == "duel" else "quiz"
        if tab == "duel" and qs.get("add"):
            try:
                fid = int(qs["add"])
                duel_patch = Patch()
                duel_patch["a"] = fid
            except ValueError:
                pass
        page, k2 = page_jeux(tab), "jeux/" + tab
        nav["jeux"] = "on"
    elif v == "projection":
        page, k2 = page_projection(), "projection"
        pres_patch = 0
    else:
        page, k2 = page_hall(), "hall"
        nav["hall"] = "on"
    if k2 == kind and page is not no_update and k2 not in ("salle",):
        # même page (ex. changement de requête) : on reconstruit quand même pour les dossiers
        pass
    return page, k2, *[nav[k] for k in NAV_KEYS], prog, salle_patch, duel_patch, pres_patch


@app.callback(Output("prog-menu", "hidden"), Input("prog-btn", "n_clicks"), Input("url", "pathname"), State("prog-menu", "hidden"), prevent_initial_call=True)
def prog_toggle(n, _p, hidden):
    if ctx.triggered_id == "prog-btn":
        return not hidden
    return True


# ======================================================================= recherche (barre du haut)
@app.callback(Output("search", "options"), Input("search", "search_value"))
def search_opts(sv):
    q = (sv or "").strip()
    if len(q) < 2:
        raise PreventUpdate
    ql = q.lower()
    films = sorted([m for m in FILMS if ql in m["title"].lower() or ql in (m.get("director") or "").lower()], key=lambda m: -m["vote_count"])[:7]
    opts = [dict(label=f"◇ Allumer « {q} » dans la salle (titres, réalisateurs, franchises, acteurs)", value="q:" + q)]
    opts += [dict(label=f"{m['title']}  ·  {m['year']} · {m.get('director') or ''}", value=f"f:{m['id']}") for m in films]
    return opts


@app.callback(Output("url", "pathname", allow_duplicate=True), Output("url", "search", allow_duplicate=True), Output("search", "value"),
              Input("search", "value"), prevent_initial_call=True)
def search_go(v):
    if not v:
        raise PreventUpdate
    if v.startswith("f:"):
        return f"{BASE}film/{v[2:]}", "", None
    return BASE + "salle", "?q=" + quote(v[2:]), None


# ======================================================================= boutons à bascule (.seg, .chip, .place-pill)
SEGS = dict(ftype=("fstore", "type", "one", ""), flang=("fstore", "lang", "one", ""), ffam=("fstore", "fams", "multi", "chip"),
            sview=("salle", "view", "one", "place-pill"), scolor=("salle", "color", "one", ""), shl=("salle", "hl", "toggle", None),
            palgo=("P-profiles", "algo", "one", "chip"), rx=("P-regression", "x", "multi1", "chip"),
            sfam=("st-local", "fam", "one", "chip"), smonth=("st-local", "month", "int", ""))


def register_seg(g, store, key, mode, base):
    outs = [Output(store, "data", allow_duplicate=True)]
    if base is not None:
        outs.append(Output(dict(type="seg", g=g, v=ALL), "className"))

    def cb(clicks, ids, data):
        if not ctx.triggered or not ctx.triggered[0]["value"] or not isinstance(ctx.triggered_id, dict):
            raise PreventUpdate
        v = ctx.triggered_id["v"]
        cur = (data or {}).get(key)
        if mode in ("multi", "multi1"):
            cur = list(cur or [])
            if v in cur:
                if mode == "multi" or len(cur) > 1:
                    cur.remove(v)
            else:
                cur.append(v)
            new, on = cur, set(cur)
        elif mode == "toggle":
            new = None if cur == v else v
            on = {new}
        elif mode == "int":
            new, on = int(v), {v}
        else:
            new, on = v, {v}
        p = Patch()
        p[key] = new
        if g == "sview" and v == "profils":
            p["color"] = "cluster"
        if base is None:
            return p
        return p, [(base + (" on" if i["v"] in on else "")).strip() for i in ids]
    app.callback(*outs, Input(dict(type="seg", g=g, v=ALL), "n_clicks"), State(dict(type="seg", g=g, v=ALL), "id"), State(store, "data"),
                 prevent_initial_call=True)(cb)


for _g, (_s, _k, _m, _b) in SEGS.items():
    register_seg(_g, _s, _k, _m, _b)


# couleur « Profil » choisie depuis le placement : resynchronise les boutons de couleur
@app.callback(Output(dict(type="seg", g="scolor", v=ALL), "className", allow_duplicate=True), Input("salle", "data"), State(dict(type="seg", g="scolor", v=ALL), "id"),
              prevent_initial_call=True)
def sync_color(st, ids):
    return ["on" if i["v"] == (st or {}).get("color") else "" for i in ids]


# ======================================================================= filtres
@app.callback(Output("fstore", "data", allow_duplicate=True), Input("f-years", "value"), Input("f-votes", "value"), Input("f-opts", "value"), prevent_initial_call=True)
def filters_num(years, votes, opts):
    p = Patch()
    p["y0"], p["y1"] = int(years[0]), int(years[1])
    p["minVotes"] = int(votes or 0)
    p["moneyOnly"] = "money" in (opts or [])
    p["infl"] = "infl" in (opts or [])
    return p


@app.callback(Output("fstore", "data", allow_duplicate=True), Output("f-years", "value"), Output("f-votes", "value"), Output("f-opts", "value"),
              Output("f-type-box", "children"), Output("f-fams-box", "children"), Output("f-lang-box", "children"), Input("f-reset", "n_clicks"), prevent_initial_call=True)
def filters_reset(_n):
    f = dict(DEFAULT_FILTERS)
    return (f, [Y0, Y1], 0, [], seg("ftype", [("all", "Tous"), ("Original", "Originaux"), ("Franchise", "Franchises"), ("Adaptation JV", "Jeux vidéo")], "all"),
            seg("ffam", [(x["key"], x["label"], x["color"]) for x in FAMILIES], [], cls="chip", wrap="chips", multi=True),
            seg("flang", [("all", "Toutes"), ("en", "Anglais"), ("other", "Autres")], "all"))


@app.callback(Output("f-count", "children"), Output("filter-badge", "children"), Output("filters-btn", "className"), Output("year-out", "children"),
              Output("votes-out", "children"), Input("fstore", "data"))
def filters_info(f):
    cx = ctx_of(f)
    f = cx.f
    n = int(f["y0"] != Y0 or f["y1"] != Y1) + int(f["type"] != "all") + int(bool(f["fams"])) + int(f["minVotes"] > 0) + int(bool(f["moneyOnly"])) + \
        int(f["lang"] != "all") + int(bool(f["infl"]))
    return ([html.B(nf(len(cx.M))), f" films projetés sur {nf(len(FILMS))}"], str(n) if n else "", "btn-ghost" + (" active" if n else ""),
            f"{f['y0']} – {f['y1']}", nf(f["minVotes"]))


@app.callback(Output("filters", "hidden"), Input("filters-btn", "n_clicks"), Input("filters-close", "n_clicks"), State("filters", "hidden"), prevent_initial_call=True)
def filters_toggle(_a, _b, hidden):
    return True if ctx.triggered_id == "filters-close" else not hidden


@app.callback(Output("f-download", "data"), Input("f-export", "n_clicks"), State("fstore", "data"), prevent_initial_call=True)
def filters_export(_n, f):
    cx = ctx_of(f)
    cols = ["imdb_id", "title", "original_title", "year", "release_date", "runtime", "budget", "revenue", "vote_average", "vote_count", "popularity", "genres",
            "director", "cast", "collection", "is_vg", "vg_source", "type", "original_language", "wiki"]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(cols)
    for m in cx.M:
        w.writerow(["|".join(m[c]) if isinstance(m.get(c), list) else ("" if m.get(c) is None else m.get(c)) for c in cols])
    return dict(content="\ufeff" + buf.getvalue(), filename="cinema360_films_filtres.csv", type="text/csv")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8051))
    print(f"CINÉMA 360 (version Dash du site) → http://127.0.0.1:{port}{BASE}")
    app.run(debug=False, host="127.0.0.1", port=port)
