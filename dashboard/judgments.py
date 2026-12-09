import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from bases import base_note
from hover import metadata, acceptance_metadata, customdata, template
from palette import NEUTRAL, POST_STATUS, POST_SYMBOL, JUDGMENT, CERTAINTY, HOVERLABEL
from data import EDUCATION, CHANNELS, filter_rows, estimate
from export_xlsx import download_pair, prototype_layout
import judgments_data as jd
import judgment_views as jv
import statement_nav as sn
import os
NOTE_MODE = os.environ.get('NOTE_MODE') == '1'
from narrative import (MODE_COMPARE, audience_phrase, explanatory_text, filters_active,
                       render_sentence, sidebar_control)


def _item_label(item):
    return jd.SHORT_ITEMS[item - 1]


def _bind_statement(nav, kind, items):
    chosen, memory = sn.prepare_selection(
        nav, kind, items,
        st.session_state.get('j_read_item'),
        sn.points_from_state(st.session_state.get('j_items_click')),
        st.session_state.get('j_statement_click'))
    st.session_state['j_read_item'] = chosen
    st.session_state['j_statement_click'] = memory


def _statement_reader(selected, labels):
    st.markdown('**' + jd.SHORT_ITEMS[selected - 1] + '**')
    st.markdown(sn.wording_line(selected, labels))
    st.caption(sn.status_line(selected))


def _statement_select(items, labels):
    selected = st.selectbox('Lire une affirmation testée', items,
                            format_func=_item_label, key='j_read_item')
    _statement_reader(selected, labels)
    return selected


def _statement_chart(table, nav, selected, axis_caption=True):
    click = nav == sn.NAV_CLICK
    fig = sn.diverging_figure(
        table,
        selected=None if nav == sn.NAV_CURRENT else selected,
        grouped=nav == sn.NAV_ALL,
        point_ids=click)
    if click:
        st.plotly_chart(fig, key='j_items_click', width='stretch', config={'displayModeBar': False},
                        on_select='rerun', selection_mode='points')
        st.caption('Prototype — cliquez une barre pour choisir la publication. '
                   'La liste reste utilisable au clavier.')
    else:
        st.plotly_chart(fig, key='j_items', width='stretch', config={'displayModeBar': False})
    if axis_caption:
        st.caption(sn.AXIS_CAPTION)
    if nav != sn.NAV_CURRENT:
        st.caption('Prototype — la publication sélectionnée est entourée ; les autres sont atténuées.')
    if nav == sn.NAV_ALL:
        st.caption('Prototype — dix publications sur un graphique : Fausses (7), puis Vraies (3).')


def reset():
    for key in ['j_age','j_education','j_gender','j_source']:
        st.session_state[key]='Tous'


# One table feeds the chart, the base note and the CSV/XLSX export.
publication_table = sn.publication_table


def show(bars):
    try:
        snapshot=jd.load_snapshot()
    except Exception as exc:
        if not jd.CACHE.exists():
            st.error(f'Préparation de l’enquête impossible : {exc}')
            return
        snapshot=json.loads(jd.CACHE.read_text(encoding='utf-8'))
        st.error(f'Actualisation refusée : {exc}. Dernière version valide affichée.')
    full=pd.DataFrame(snapshot['records'])
    with st.sidebar:
        st.header('Public observé · enquête fausses informations')
        age=st.selectbox('Âge', ['Tous']+jd.AGES,key='j_age')
        edu=st.selectbox('Niveau d’études',['Tous']+EDUCATION,key='j_education')
        gender=st.selectbox('Genre',['Tous','Homme','Femme','Non binaire'],key='j_gender')
        source=st.selectbox('Canal préféré',['Tous']+CHANNELS+['Non renseigné'],key='j_source')
        st.button('Réinitialiser les filtres',on_click=reset,key='j_reset',width='stretch')
        st.caption('Filtres propres à cette enquête : aucun répondant n’est joint aux baromètres des rubriques 1 et 2.')
        narrative_mode = sidebar_control()
        if st.button('Recalculer cette enquête',key='j_refresh',width='stretch'):
            try:
                jd.load_snapshot(force=True)
                st.rerun()
            except Exception as exc:
                st.error(f'Actualisation refusée : {exc}')
        if os.environ.get('NOTE_MODE') == '1':
            representation=jv.DIVERGING
        else:
            representation=st.selectbox('Représentation (prototype)',jv.OPTIONS,key='j_representation')
            st.caption(jv.PROTOTYPE_NOTE)
    f=filter_rows(full,age,edu,gender)
    if source!='Tous':
        f=f[f.preferred==source]
    st.subheader('Comment les publics jugent-ils l’information ?')
    st.caption('ARCOM · Enquête fausses informations · Terrain du 14 au 26 novembre 2025 · Résultats pondérés')
    cols=st.columns(3)
    cols[0].metric('Répondants sélectionnés',f'{len(f):,}'.replace(',',' '))
    cols[1].metric('Publications fausses testées','7')
    cols[2].metric('Publications vraies testées','3')
    st.info('Dix publications sélectionnées, présentées sous forme de posts de réseaux sociaux. '
            'Les résultats décrivent les jugements sur ces publications, pas une capacité générale ni la quantité de faux sur un média.')
    if len(f)<50:
        st.warning('Base insuffisante (n < 50) : pourcentages masqués. Élargissez les filtres.')
    exports=[]
    left,right=st.columns(2,gap='large')
    with left,st.container(border=True):
        st.subheader('1. Acceptation des publications vraies et fausses')
        st.caption('Acceptation = « exacte » ou « plutôt exacte » · Moyenne des réponses, pas part de personnes « trompées »')
        summary=acceptance_metadata(jd.acceptance(f))
        bars(summary,'channel',key='j_acceptance')
        base_note(summary, len(full), len(f), 'acceptance', 'misinformation', label='channel')
        reference = jd.acceptance(full) if narrative_mode == MODE_COMPARE and filters_active(age, edu, gender, source) else None
        render_sentence(explanatory_text(
            summary, mode=narrative_mode, audience=audience_phrase(age, edu, gender, source),
            reference=reference, kind='paired'))
        exports.append(summary.assign(view='Acceptation moyenne'))
        if NOTE_MODE and 'j_compare' not in st.session_state:
            st.session_state['j_compare']='Âge'
        dimension=st.selectbox('Comparer les publics',['Aucune comparaison','Âge','Niveau d’études','Canal préféré'],key='j_compare')
        if dimension!='Aucune comparaison':
            field={'Âge':'age','Niveau d’études':'education','Canal préféré':'preferred'}[dimension]
            tables=[]
            for name,g in f.groupby(field,sort=False):
                tables.append(acceptance_metadata(jd.acceptance(g)).assign(group=f'{name} · n={len(g)}'))
            if tables:
                comp=pd.concat(tables)
                fig=go.Figure()
                for label in ['Publications fausses','Publications vraies']:
                    sub=comp[comp.channel==label]
                    fig.add_trace(go.Scatter(x=sub.percent,y=sub.group,mode='markers',name=label,
                        marker=dict(color=POST_STATUS[label],size=10,symbol=POST_SYMBOL[label]),
                        customdata=customdata(sub), hovertemplate=template('%{y}<br>%{fullData.name}')))
                fig.update_layout(hoverlabel=HOVERLABEL, height=max(270,len(tables)*35+90),margin=dict(l=0,r=10,t=10,b=20),
                    xaxis=dict(range=[0,100],ticksuffix=' %'),legend=dict(orientation='h'),yaxis=dict(autorange='reversed'))
                st.plotly_chart(fig,key='j_comparison',width='stretch',config={'displayModeBar':False})
                base_note(comp.assign(group=comp.group.str.rsplit(' · n=', n=1).str[0]),
                          len(full), len(f), 'acceptance', 'misinformation',
                          label='group', per_row=True)
                st.caption('Les filtres restent actifs ; différences descriptives.')
                exports.append(comp.assign(view='Acceptation par public'))
        st.caption('Accepter moins de faux peut aller avec le rejet de davantage de vrai : toujours lire les deux mesures ensemble.')
    with right,st.container(border=True):
        st.subheader('2. Jugements publication par publication')
        if representation==jv.DIVERGING:
            if os.environ.get('NOTE_MODE') == '1':
                nav=sn.NAV_CURRENT
            else:
                nav=st.radio('Navigation des publications (prototype)',sn.NAV_OPTIONS,
                             key='j_statement_nav',help=sn.PROTOTYPE_NOTE)
                st.caption(sn.PROTOTYPE_NOTE)
        else:
            # The navigation prototype only applies to the diverging chart.
            nav=sn.NAV_ABOVE
        # The kind radio only filters the chart. Hidden when all ten are already shown.
        if nav==sn.NAV_ALL or representation==jv.ACCEPTED:
            kind=st.session_state.get('j_items_kind', sn.KIND_FALSE)
            if kind not in (sn.KIND_FALSE, sn.KIND_TRUE):
                kind=sn.KIND_FALSE
            chart_items=sn.ALL_ITEMS
        else:
            kind=st.radio('Publications à afficher',[sn.KIND_FALSE, sn.KIND_TRUE],
                          horizontal=True, key='j_items_kind')
            chart_items=sn.items_for_kind(kind)
        # Export the rows on this chart: the active set, or all ten in the all-ten views.
        export_table=publication_table(f, chart_items)
        chart_table=export_table
        _bind_statement(nav,kind,chart_items)
        # The statement (theme, wording, FAUSSE/VRAIE) always sits above the chart.
        if nav!=sn.NAV_CURRENT:
            st.caption(sn.COVERAGE_LINE)
        selected=_statement_select(chart_items,snapshot['labels'])
        if representation==jv.DIVERGING:
            # The reading note below replaces the short axis caption.
            _statement_chart(chart_table,nav,selected,axis_caption=False)
        else:
            st.plotly_chart(jv.figure(chart_table,representation),key='j_items',width='stretch',
                            config={'displayModeBar':False})
        st.markdown(jv.reading(representation))
        base_note(chart_table, len(full), len(f), 'items', 'misinformation', label='claim')
        exports.append(export_table.assign(view='Jugements par publication'))
    if not NOTE_MODE:
        left,right=st.columns(2,gap='large')
        with left,st.container(border=True):
            st.subheader('3. Exactitude du jugement et certitude')
            kind=st.radio('Jeu de publications',['Fausses','Vraies'],horizontal=True,key='j_certainty_kind')
            states=jd.correctness(f,range(1,8) if kind=='Fausses' else range(8,11))
            item_codes = '1–7' if kind=='Fausses' else '8–10'
            states=metadata(states, 'certainty', 'misinformation', f'CRED_{item_codes} ; DEG_{item_codes}')
            fig=go.Figure()
            for _,r in states.iterrows():
                fig.add_trace(go.Bar(x=[r.percent],y=['Réponses moyennes'],orientation='h',name=r.channel,
                    marker_color=CERTAINTY.get(r.channel, NEUTRAL),
                    text=[f'{r.percent:.1f} %' if pd.notna(r.percent) and r.percent>7 else ''],
                    textposition='inside',insidetextfont=dict(color='white'),
                    customdata=customdata(states.loc[[r.name]]), hovertemplate=template('%{fullData.name}')))
            fig.update_layout(hoverlabel=HOVERLABEL, barmode='stack',height=250,margin=dict(l=0,r=5,t=5,b=20),
                              xaxis=dict(range=[0,100],ticksuffix=' %'),legend=dict(orientation='h'))
            st.plotly_chart(fig,key='j_certainty',width='stretch',config={'displayModeBar':False})
            base_note(states, len(full), len(f), 'certainty', 'misinformation', label='channel')
            st.caption('Certain = « tout à fait » ou « plutôt certain ». Correct = rejet d’un faux ou acceptation d’un vrai. '
                       'Moyenne des réponses par personne, puis pondération.')
            exports.append(states.assign(view='Exactitude et certitude',item_set=kind))
        with right,st.container(border=True):
            st.subheader('4. Critères de jugement déclarés')
            first=st.toggle('Uniquement le premier critère cité',key='j_first_criterion')
            st.caption('Premier critère cité' if first else 'Cité parmi les trois premiers · Plusieurs critères possibles')
            criteria=pd.DataFrame([dict(channel=label,**estimate(f,f'criterion_{i}',[1] if first else [1,2,3]))
                                   for i,label in enumerate(jd.CRITERIA,1)])
            criteria=metadata(criteria, 'criteria', 'misinformation',
                              [f'CRITEVAL_{i} ; CRITEVAL_BASETOTALE_{i}' for i in range(1,9)])
            bars(criteria,'channel',key='j_criteria')
            base_note(criteria, len(full), len(f), 'criteria', 'misinformation', label='channel')
            st.caption('Réponse rétrospective sur les éléments utilisés : ce graphique ne démontre pas leur influence réelle. '
                       'La modalité « non cité » est explicitement fournie dans la base complète.')
            exports.append(criteria.assign(view='Critères premier cité' if first else 'Critères top 3'))
    with st.expander('Sources, définitions et téléchargement · Jugements'):
        st.markdown(f'[ARCOM — Les Français et les fausses informations]({jd.URL})')
        st.write('Fichier diffusé : 2 001 répondants de 15 ans et plus ; publication annonçant 2 000. '
                 'Terrain en ligne du 14 au 26 novembre 2025. Poids POIDS. '
                 'CRED_1–7 : publications fausses ; CRED_8–10 : vraies ; DEG_1–10 : certitude ; '
                 'CRITEVAL et CRITEVAL_BASETOTALE : rang des critères déclarés.')
        st.write('Les dix réponses d’une personne ne constituent pas dix répondants indépendants. '
                 'Pas de score dérivé de détection non réconcilié, pas de comparaison causale entre médias. '
                 'Seuil de projet n < 50 : pourcentages masqués. Le canal préféré ne signifie pas usage exclusif.')
        st.caption('Préparation UTC : '+snapshot['prepared_utc'])
        layout=prototype_layout('j_layout')
        download_pair(
            'Télécharger les résultats filtrés · Jugements',
            pd.concat(exports).to_csv(index=False).encode('utf-8-sig'),
            'jugements_filtres.csv',
            xlsx_key='j_xlsx', xlsx_name='jugements_filtres.xlsx',
            exports=exports, layout=layout,
            panel_title='Jugements',
            filters={
                'Âge': age, 'Niveau d’études': edu, 'Genre': gender, 'Canal préféré': source,
                'Comparaison des publics': dimension,
                'Publications (jugements)': st.session_state.get('j_items_kind', 'Fausses'),
                **({} if NOTE_MODE else {'Jeu exactitude / certitude': kind,
                                         'Critères': 'Premier cité' if first else 'Top 3'}),
            },
            sources=[('ARCOM — Les Français et les fausses informations', jd.URL)],
            fieldwork='14–26 novembre 2025. Enquête en ligne, 15 ans et plus.',
            weighting='POIDS',
            prepared_utc=snapshot['prepared_utc'],
            caveats=[
                'Fichier diffusé : 2 001 répondants ; publication annonçant 2 000. Tous les enregistrements diffusés sont conservés.',
                'Les dix réponses d’une personne ne constituent pas dix répondants indépendants.',
                'Pas de score dérivé de détection non réconcilié, pas de comparaison causale entre médias.',
                'Le canal préféré ne signifie pas usage exclusif.',
                'Aucun répondant n’est joint aux baromètres des rubriques 1 et 2.',
            ])
    @st.fragment(run_every=60)
    def monitor():
        try:
            if jd.signature()!=snapshot['signature']:
                jd.load_snapshot()
                st.rerun()
        except Exception as exc:
            st.error(f'Actualisation refusée : {exc}. Dernière version valide affichée.')
    monitor()
