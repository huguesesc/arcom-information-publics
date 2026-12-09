import os
import pandas as pd
import streamlit as st
from bases import base_note
from hover import metadata
from data import EDUCATION,CHANNELS,filter_rows,estimate
from export_xlsx import download_pair, prototype_layout
import judgments_data as jd
from narrative import (MODE_COMPARE, audience_phrase, explanatory_text, filters_active,
                       render_sentence, sidebar_control)

def show(bars):
    try:
        snapshot=jd.load_snapshot()
    except Exception as exc:
        st.error(f'Préparation impossible : {exc}')
        return
    with st.sidebar:
        st.header('Public observé · enquête fausses informations')
        age=st.selectbox('Âge',['Tous']+jd.AGES,key='b_age')
        edu=st.selectbox('Niveau d’études',['Tous']+EDUCATION,key='b_edu')
        gender=st.selectbox('Genre',['Tous','Homme','Femme','Non binaire'],key='b_gender')
        source=st.selectbox('Canal préféré',['Tous']+CHANNELS+['Non renseigné'],key='b_source')
        def reset():
            for k in ['b_age','b_edu','b_gender','b_source']: st.session_state[k]='Tous'
        st.button('Réinitialiser les filtres',on_click=reset,key='b_reset')
        narrative_mode = sidebar_control()
    full=pd.DataFrame(snapshot['records'])
    f=filter_rows(full,age,edu,gender)
    if source!='Tous': f=f[f.preferred.eq(source)]
    st.subheader('Ce que les publics disent de leur exposition et de leur vigilance' if os.environ.get('NOTE_MODE') == '1' else 'Vérifier, réagir et partager')
    st.caption('ARCOM · 14–26 novembre 2025 · Comportements déclarés · Résultats pondérés')
    st.info('L’exposition concerne les médias et Internet en général. Elle n’est pas attribuée au canal préféré. Les réponses décrivent des déclarations, pas des actions observées.')
    metric_rows=[]
    cols=st.columns(3)
    headline_specs = [('Exposition au moins hebdomadaire','FAKE1',[1,2,3]),
                      ('Vérifient toujours avant partage','FAKE3B',[1]),
                      ('Ont déjà partagé une information fausse','FAKE3',[1,2])]
    headlines=[]
    for col,(label,field,codes) in zip(cols, headline_specs):
        result=estimate(f,field,codes)
        headlines.append((label, field, codes, result))
        metric_rows.append(dict(channel=label, **result))
        col.metric(label,'Base insuffisante' if result['percent'] is None else f"{result['percent']:.1f} %")
    base_note(pd.DataFrame(metric_rows), len(full), len(f), 'FAKE1', 'misinformation')
    headline_table=pd.DataFrame([dict(label=label, **result) for label, _, _, result in headlines])
    reference=None
    if narrative_mode==MODE_COMPARE and filters_active(age, edu, gender, source):
        reference=pd.DataFrame([dict(label=label, **estimate(full, field, codes))
                                 for label, field, codes, _ in headlines])
    render_sentence(explanatory_text(
        headline_table, mode=narrative_mode,
        audience=audience_phrase(age, edu, gender, source),
        reference=reference, kind='headlines'))
    st.caption(f'Public sélectionné : n={len(f)}. Pourcentages masqués si la base valide est inférieure à 50.')
    specs=[(('Vérification avant partage' if os.environ.get('NOTE_MODE') == '1' else '1. Vérification avant partage'),'FAKE3B',{1:'Toujours',2:'Souvent',3:'Parfois',4:'Jamais'},'Fréquence déclarée de vérification avant de partager.'),
      (('Partage antérieur de fausses informations' if os.environ.get('NOTE_MODE') == '1' else '2. Partage antérieur de fausses informations'),'FAKE3',{1:'En sachant que c’était faux',2:'En pensant que c’était vrai',3:'Jamais',4:'Autre'},'Expérience passée, pas fréquence de partage. Les réponses « autre » restent dans la base.'),
      ('3. Réaction la plus fréquente','FAKE2',{1:'Ignorer / passer à autre chose',2:'Signaler',3:'En discuter',4:'Essayer de vérifier',5:'Commenter pour contester',6:'Autre'},'Uniquement parmi les personnes exposées. Les personnes déclarant ne jamais rencontrer de faux ne sont pas classées « ignorer ».'),
      (('Exposition déclarée' if os.environ.get('NOTE_MODE') == '1' else '4. Exposition déclarée'),'FAKE1',{1:'Plusieurs fois par jour',2:'Au moins une fois par jour',3:'Au moins une fois par semaine',4:'Au moins une fois par mois',5:'Moins souvent',6:'Jamais'},'Rencontre d’informations jugées fausses ou trompeuses, tous médias / Internet.')]
    exports=[]
    if os.environ.get('NOTE_MODE') == '1':
        specs=[s for s in specs if s[1] != 'FAKE2']
    for start in [0,2]:
        columns=st.columns(2,gap='large')
        for col,(title,field,labels,note) in zip(columns,specs[start:start+2]):
            with col,st.container(border=True):
                st.subheader(title);st.caption(note)
                table=pd.DataFrame([dict(channel=label,**estimate(f,field,[code])) for code,label in labels.items()])
                table=metadata(table, field, 'misinformation', field)
                bars(table,'channel',key='b_'+field)
                base_note(table, len(full), len(f), field, 'misinformation',
                          missing=int(f[field].isna().sum()))
                exports.append(table.assign(indicator=field))
    with st.expander('Sources et résultats filtrés'):
        st.markdown(f'[ARCOM — Les Français et les fausses informations]({jd.URL})')
        st.write('FAKE1 : exposition ; FAKE2 : réaction principale ; FAKE3 : partage antérieur ; FAKE3B : vérification. Poids POIDS. Base totale diffusée : 2 001 personnes ; base réaction : 1 931 avant filtres. Enquête distincte des baromètres des panneaux 1 et 2.')
        layout=prototype_layout('b_layout')
        download_pair(
            'Télécharger les résultats filtrés',
            pd.concat(exports).to_csv(index=False).encode('utf-8-sig'),
            'verification_partage.csv',
            xlsx_key='b_xlsx', xlsx_name='verification_partage.xlsx',
            exports=exports, layout=layout,
            panel_title='Vérification et partage',
            filters={'Âge': age, 'Niveau d’études': edu, 'Genre': gender, 'Canal préféré': source},
            sources=[('ARCOM — Les Français et les fausses informations', jd.URL)],
            fieldwork='14–26 novembre 2025. Enquête en ligne, 15 ans et plus.',
            weighting='POIDS',
            prepared_utc=snapshot['prepared_utc'],
            caveats=[
                'Comportements déclarés, pas des actions observées.',
                'L’exposition concerne les médias et Internet en général. Elle n’est pas attribuée au canal préféré.',
                'FAKE2 (réaction) uniquement parmi les personnes exposées. Base réaction : 1 931 avant filtres.',
                'Enquête distincte des baromètres des panneaux 1 et 2. Base totale diffusée : 2 001 personnes.',
            ])
    @st.fragment(run_every=60)
    def monitor():
        try:
            if jd.signature()!=snapshot['signature']:
                jd.load_snapshot();st.rerun()
        except Exception as exc: st.error(f'Actualisation refusée : {exc}')
    monitor()
