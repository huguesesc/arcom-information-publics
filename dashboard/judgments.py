import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from data import EDUCATION, CHANNELS, filter_rows, estimate
from export_xlsx import download_pair, prototype_layout
import judgments_data as jd


def reset():
    for key in ['j_age','j_education','j_gender','j_source']:
        st.session_state[key]='Tous'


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
        if st.button('Recalculer cette enquête',key='j_refresh',width='stretch'):
            try:
                jd.load_snapshot(force=True)
                st.rerun()
            except Exception as exc:
                st.error(f'Actualisation refusée : {exc}')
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
        summary=jd.acceptance(f)
        bars(summary,'channel',key='j_acceptance')
        exports.append(summary.assign(view='Acceptation moyenne'))
        dimension=st.selectbox('Comparer les publics',['Aucune comparaison','Âge','Niveau d’études','Canal préféré'],key='j_compare')
        if dimension!='Aucune comparaison':
            field={'Âge':'age','Niveau d’études':'education','Canal préféré':'preferred'}[dimension]
            tables=[]
            for name,g in f.groupby(field,sort=False):
                tables.append(jd.acceptance(g).assign(group=f'{name} · n={len(g)}'))
            if tables:
                comp=pd.concat(tables)
                fig=go.Figure()
                for label,color,symbol in [('Publications fausses','#B06F54','circle'),('Publications vraies','#12796C','diamond')]:
                    sub=comp[comp.channel==label]
                    fig.add_trace(go.Scatter(x=sub.percent,y=sub.group,mode='markers',name=label,
                        marker=dict(color=color,size=10,symbol=symbol),
                        hovertemplate='%{y}<br>%{x:.1f} %<extra>%{fullData.name}</extra>'))
                fig.update_layout(height=max(270,len(tables)*35+90),margin=dict(l=0,r=10,t=10,b=20),
                    xaxis=dict(range=[0,100],ticksuffix=' %'),legend=dict(orientation='h'),yaxis=dict(autorange='reversed'))
                st.plotly_chart(fig,key='j_comparison',width='stretch',config={'displayModeBar':False})
                st.caption('Les filtres restent actifs. Points masqués si la base du groupe est inférieure à 50 ; différences descriptives.')
                exports.append(comp.assign(view='Acceptation par public'))
        st.caption('Accepter moins de faux peut aller avec le rejet de davantage de vrai : toujours lire les deux mesures ensemble.')
    with right,st.container(border=True):
        st.subheader('2. Jugements publication par publication')
        kind=st.radio('Publications à afficher',['Fausses','Vraies'],horizontal=True,key='j_items_kind')
        items=list(range(1,8)) if kind=='Fausses' else list(range(8,11))
        rows=[]
        for i in items:
            for code,label in [(4,'Inexacte'),(3,'Plutôt inexacte'),(2,'Plutôt exacte'),(1,'Exacte')]:
                rows.append(dict(item=i,claim=jd.SHORT_ITEMS[i-1],response=label,code=code,
                                 **estimate(f,f'CRED_{i}',[code])))
        table=pd.DataFrame(rows)
        fig=go.Figure()
        for code,label,color in [(3,'Plutôt inexacte','#CF9E88'),(4,'Inexacte','#A96348'),
                                  (2,'Plutôt exacte','#83B5A8'),(1,'Exacte','#12796C')]:
            sub=table[table.code==code]
            signed=sub.percent*(-1 if code>=3 else 1)
            fig.add_trace(go.Bar(x=signed,y=sub.claim,orientation='h',name=label,marker_color=color,
                customdata=sub[['percent','n']],
                hovertemplate='%{y}<br>%{fullData.name} : %{customdata[0]:.1f} % · n=%{customdata[1]}<extra></extra>'))
        fig.update_layout(barmode='relative',height=max(280,len(items)*40+100),
            margin=dict(l=0,r=5,t=10,b=20),xaxis=dict(range=[-100,100],tickvals=[-100,-50,0,50,100],
            ticktext=['100 %','50 %','0','50 %','100 %']),yaxis=dict(autorange='reversed'),
            legend=dict(orientation='h'),bargap=.35)
        st.plotly_chart(fig,key='j_items',width='stretch',config={'displayModeBar':False})
        st.caption('À gauche : jugée inexacte. À droite : jugée exacte. La couleur représente le jugement, pas la vérité du post.')
        selected=st.selectbox('Lire une affirmation testée',items,
                              format_func=lambda i:jd.SHORT_ITEMS[i-1],key='j_read_item')
        st.markdown('**Affirmation présentée :** '+snapshot['labels'][str(selected)])
        st.caption('Statut dans l’étude : '+('FAUSSE' if selected<=7 else 'VRAIE')+'. Ces formulations décrivent le test de novembre 2025.')
        exports.append(table.assign(view='Jugements par publication'))
    left,right=st.columns(2,gap='large')
    with left,st.container(border=True):
        st.subheader('3. Exactitude du jugement et certitude')
        kind=st.radio('Jeu de publications',['Fausses','Vraies'],horizontal=True,key='j_certainty_kind')
        states=jd.correctness(f,range(1,8) if kind=='Fausses' else range(8,11))
        fig=go.Figure()
        colors=['#12796C','#83B5A8','#A96348','#CF9E88']
        for (_,r),color in zip(states.iterrows(),colors):
            fig.add_trace(go.Bar(x=[r.percent],y=['Réponses moyennes'],orientation='h',name=r.channel,
                marker_color=color,text=[f'{r.percent:.1f} %' if pd.notna(r.percent) and r.percent>7 else ''],
                textposition='inside',insidetextfont=dict(color='white'),
                hovertemplate='%{fullData.name} : %{x:.1f} %<extra></extra>'))
        fig.update_layout(barmode='stack',height=250,margin=dict(l=0,r=5,t=5,b=20),
                          xaxis=dict(range=[0,100],ticksuffix=' %'),legend=dict(orientation='h'))
        st.plotly_chart(fig,key='j_certainty',width='stretch',config={'displayModeBar':False})
        st.caption('Certain = « tout à fait » ou « plutôt certain ». Correct = rejet d’un faux ou acceptation d’un vrai. '
                   f'Base : n={len(f)} personnes ; moyenne des réponses par personne, puis pondération.')
        exports.append(states.assign(view='Exactitude et certitude',item_set=kind))
    with right,st.container(border=True):
        st.subheader('4. Critères de jugement déclarés')
        first=st.toggle('Uniquement le premier critère cité',key='j_first_criterion')
        st.caption('Premier critère cité' if first else 'Cité parmi les trois premiers · Plusieurs critères possibles')
        criteria=pd.DataFrame([dict(channel=label,**estimate(f,f'criterion_{i}',[1] if first else [1,2,3]))
                               for i,label in enumerate(jd.CRITERIA,1)])
        bars(criteria,'channel','#6C8579',key='j_criteria')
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
                'Jeu exactitude / certitude': kind,
                'Critères': 'Premier cité' if first else 'Top 3',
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
