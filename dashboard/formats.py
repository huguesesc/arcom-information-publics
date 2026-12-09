"""Second dashboard panel: conditional format preferences, separate surveys."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from bases import base_note
from hover import metadata, customdata, template
from palette import NEUTRAL, AGE, LENGTH, LIVE, HOVERLABEL
from data import SOURCE_URL, estimate, signature, load_snapshot
from narrative import (MODE_COMPARE, audience_phrase, explanatory_text, filters_active,
                       format_subject, render_sentence)
from export_xlsx import download_pair, prototype_layout

FORMATS = {1: 'Audio / son', 2: 'Écrit', 3: 'Vidéo', 4: 'Photos / images'}
LENGTHS = {1: 'Plus de 20 min', 2: '5 à 20 min', 3: 'Moins de 5 min'}
DISCOVERY = {1: 'Recommandations à l’accueil', 2: 'Barre de recherche',
             3: 'Onglet abonnements', 4: 'Onglet explorer', 5: 'Notifications', 6: 'Aucun'}

def preference_table(frame):
    return pd.DataFrame([dict(channel=label, **estimate(frame, f'format_{i}', [1]))
                         for i, label in FORMATS.items()])


def distribution(frame, field, labels, group):
    table = pd.DataFrame([dict(group=group, response=label, **estimate(frame, field, [code]))
                          for code, label in labels.items()])
    if field.startswith(('length_', 'live_')):
        family, i = field.split('_')
        prefix = 'FORMAT3' if family == 'length' else 'FORMAT2'
        return metadata(table, family, '2023', f'{prefix}_LR{i}_{prefix}_{i}_R')
    return metadata(table, field, '2025', 'YT2_R1' if field == 'youtube_discovery' else 'YT4_R')


def stacked(table, key, colors=None):
    fig = go.Figure()
    groups = table.group.unique().tolist()
    colors = colors or {}
    for response in table.response.unique():
        sub = table[table.response == response]
        fig.add_trace(go.Bar(y=sub.group, x=sub.percent, orientation='h', name=response,
            marker_color=colors.get(response, NEUTRAL), customdata=customdata(sub),
            text=[f'{x:.0f} %' if pd.notna(x) and x >= 9 else '' for x in sub.percent],
            textposition='inside', insidetextfont=dict(color='white'),
            hovertemplate=template('%{y}<br>%{fullData.name}')))
    fig.update_layout(hoverlabel=HOVERLABEL, barmode='stack', height=max(190, len(groups) * 65 + 110),
        margin=dict(l=0, r=10, t=5, b=15), xaxis=dict(range=[0, 100], ticksuffix=' %'),
        yaxis=dict(autorange='reversed'), legend=dict(orientation='h', y=-.25),
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
    st.plotly_chart(fig, key=key, width='stretch', config={'displayModeBar': False})


def show(frames, snapshot, bars, filters=None, narrative_mode='Aucun', age='Tous', education='Tous', gender='Tous'):
    old, recent = frames['2023'], frames['2025']
    st.subheader('Quels formats les publics préfèrent-ils ?')
    st.caption('Préférences déclarées pour s’informer · Résultats pondérés · Les deux enquêtes restent distinctes')
    a, b = st.columns(2)
    a.metric('Public sélectionné · terrain 2023', f'{len(old):,}'.replace(',', ' '))
    b.metric('Public sélectionné · terrain 2025', f'{len(recent):,}'.replace(',', ' '))
    exports = []
    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        st.subheader('1. Formats privilégiés pour s’informer')
        st.caption('Terrain 2023 · Plusieurs réponses possibles : les parts ne totalisent pas nécessairement 100 %')
        compare = st.toggle('Comparer les groupes d’âge', key='format_age_comparison')
        pref = metadata(preference_table(old), 'formats', '2023', 'FORMAT_R_1–4')
        if not compare:
            bars(pref, 'channel', key='format_preference')
            base_note(pref, len(snapshot['waves']['2023']), len(old), 'formats', '2023')
            reference = None
            if narrative_mode == MODE_COMPARE and filters_active(age, education, gender):
                reference = metadata(preference_table(pd.DataFrame(snapshot['waves']['2023'])), 'formats', '2023', 'FORMAT_R_1–4')
            render_sentence(explanatory_text(
                pref, mode=narrative_mode, audience=audience_phrase(age, education, gender),
                subject=format_subject(), reference=reference))
        else:
            # shortcut: one table per age group, so the prototype sentence stays on the bar chart only
            fig = go.Figure()
            age_tables = []
            # All demographic filters remain active, including any selected age.
            for age, group in old.groupby('age', sort=True):
                table = pd.DataFrame([dict(channel=label, **estimate(group, f'format_{i}', [1]))
                                      for i, label in FORMATS.items()])
                table = metadata(table, 'formats', '2023', 'FORMAT_R_1–4')
                color, symbol = AGE.get(age, (NEUTRAL, 'circle'))
                fig.add_trace(go.Scatter(x=table.percent, y=table.channel, mode='markers',
                    name=f'{age} · n={len(group)}', marker=dict(size=11, color=color, symbol=symbol),
                    customdata=customdata(table), hovertemplate=template('%{y}<br>%{fullData.name}')))
                age_tables.append(table.assign(age_group=age))
                exports.append(table.assign(view='Formats par âge', age_group=age, wave='2023'))
            fig.update_layout(hoverlabel=HOVERLABEL, height=290, margin=dict(l=0, r=15, t=5, b=20),
                xaxis=dict(range=[0,100], ticksuffix=' %'), yaxis=dict(autorange='reversed'),
                legend=dict(orientation='h'), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, key='format_age_dots', width='stretch', config={'displayModeBar': False})
            age_bases = (pd.concat(age_tables) if age_tables else pref.assign(age_group='Aucun groupe'))
            base_note(age_bases, len(snapshot['waves']['2023']), len(old), 'formats', '2023',
                      label='age_group', per_row=True)
            st.caption('Les filtres restent actifs ; sélectionner « Tous » pour l’âge permet de comparer les trois groupes.')
        st.caption('Les photos/images sont une quatrième réponse du questionnaire.')
        exports.append(pref.assign(view='Formats privilégiés', wave='2023'))
    with right, st.container(border=True):
        st.subheader('2. Longueur préférée selon le format')
        st.caption('Terrain 2023 · Chaque ligne porte uniquement sur les personnes privilégiant ce format')
        lengths = pd.concat([distribution(old, f'length_{i}', LENGTHS, FORMATS[i]) for i in [1,2,3]])
        stacked(lengths, 'format_lengths', LENGTH)
        base_note(lengths, len(snapshot['waves']['2023']), len(old), 'length', '2023',
                  label='group', per_row=True)
        st.caption('Bornes en minutes telles que proposées dans l’enquête, y compris pour l’écrit. '
                   'Les bases diffèrent et les mêmes personnes peuvent figurer sur plusieurs lignes.')
        exports.append(lengths.assign(view='Longueur par format', wave='2023'))
    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        st.subheader('3. En direct ou à la demande ?')
        st.caption('Terrain 2023 · Parmi les personnes privilégiant l’audio ou la vidéo, respectivement')
        live = pd.concat([distribution(old, f'live_{i}', {1:'En direct', 2:'Replay / différé'},
                                      FORMATS[i]) for i in [1,3]])
        stacked(live, 'format_live', LIVE)
        base_note(live, len(snapshot['waves']['2023']), len(old), 'live', '2023',
                  label='group', per_row=True)
        exports.append(live.assign(view='Direct ou replay', wave='2023'))
    with right, st.container(border=True):
        st.subheader('4. S’informer sur YouTube')
        st.caption('Terrain juin–juillet 2025 (édition 2026) · Parmi les répondants à ces questions sur l’information via YouTube. '
                   'Non comparable, comme une évolution historique, aux questions formats, longueur et direct/replay (terrain fin 2023, édition 2024).')
        st.markdown('**Comment les vidéos sont-elles trouvées ?**')
        discovery = distribution(recent, 'youtube_discovery', DISCOVERY, 'YouTube')
        bars(discovery.rename(columns={'response':'channel'}), 'channel', key='youtube_discovery')
        base_note(discovery, len(snapshot['waves']['2025']), len(recent),
                  'youtube_discovery', '2025', label='response')
        st.caption('Premier mode cité, pas genres des vidéos ni ensemble des modes utilisés.')
        st.markdown('**Quelle durée est privilégiée ?**')
        yt_length = distribution(recent, 'youtube_length', LENGTHS, 'YouTube')
        stacked(yt_length, 'youtube_length', LENGTH)
        base_note(yt_length, len(snapshot['waves']['2025']), len(recent), 'youtube_length', '2025',
                  label='group', per_row=True)
        exports.extend([discovery.assign(view='YouTube découverte', wave='2025'),
                        yt_length.assign(view='YouTube durée', wave='2025')])
    with st.expander('Sources, bases et résultats filtrés · Formats'):
        st.markdown(f'[ARCOM — Les Français et l’information, baromètre]({SOURCE_URL})')
        st.write('Édition 2024 : FORMAT_R, FORMAT3 et FORMAT2 ; terrain du 22 novembre au 20 décembre 2023. '
                 'Édition 2026 : YT2_R1 et YT4_R ; terrain du 16 juin au 23 juillet 2025. '
                 'Pondérations propres à chaque vague. Les non-réponses routées ne valent pas zéro.')
        st.write('Les préférences mesurent des déclarations, pas l’efficacité d’un format pour comprendre ou vérifier. '
                 'Les questions de durée et de direct/replay ne sont pas posées à tout le monde. '
                 'Chaque graphique affiche sa base. Seuil de projet : pourcentages masqués si n < 50.')
        st.caption('Préparation UTC : ' + snapshot['prepared_utc'])
        chosen = dict(filters or {})
        chosen['Comparaison par âge'] = 'Oui' if compare else 'Non'
        layout = prototype_layout('p2_layout')
        download_pair(
            'Télécharger les résultats filtrés · Formats',
            pd.concat(exports).to_csv(index=False).encode('utf-8-sig'),
            'formats_filtres.csv',
            xlsx_key='p2_xlsx', xlsx_name='formats_filtres.xlsx',
            exports=exports, layout=layout,
            panel_title='Formats', filters=chosen,
            sources=[('ARCOM — Les Français et l’information, baromètre', SOURCE_URL)],
            fieldwork='Formats, longueur et direct/replay : 22 novembre–20 décembre 2023 (édition 2024). YouTube : 16 juin–23 juillet 2025 (édition 2026).',
            weighting='POIDS03 (édition 2024, terrain 2023) ; POIDS (édition 2026, terrain 2025).',
            prepared_utc=snapshot['prepared_utc'],
            caveats=[
                'Ces questions ne constituent pas une évolution historique comparable.',
                'Les non-réponses routées ne valent pas zéro.',
                'Les préférences mesurent des déclarations, pas l’efficacité d’un format.',
                'Les questions de durée et de direct/replay ne sont pas posées à tout le monde.',
                'Plusieurs réponses possibles pour les formats : les parts ne totalisent pas nécessairement 100 %.',
            ])

    @st.fragment(run_every=60)
    def monitor():
        try:
            if signature() != snapshot['signature']:
                load_snapshot()
                st.rerun()
        except Exception as exc:
            st.error(f'Actualisation refusée : {exc}. Dernière version valide affichée.')
    monitor()
