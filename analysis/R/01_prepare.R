# Build the respondent file and the long respondent x statement file.
source("analysis/R/00_setup.R")
if (!file.exists(RAW_XLSX)) stop("Fichier absent. Lancer d'abord : python scripts/fetch_dashboard_data.py")

raw <- as.data.table(readxl::read_excel(RAW_XLSX, sheet = "RECORDS", guess_max = 3000))
num <- function(x) suppressWarnings(as.numeric(gsub(",", ".", as.character(x))))
stopifnot(!anyDuplicated(raw$RECORD), nrow(raw) == 2001)

# Ten tested statements (dictionary C_DDATE). 1-7 false, 8-10 true (as in dashboard/judgments_data.py).
ITEMS <- data.table(
  item = 1:10,
  short = c("Soignants et vaccination", "Cartes météo de TF1", "Éoliennes et microfibres",
            "Prêt de véhicule", "Manifestation à Londres", "Zelensky et aide internationale",
            "Publicités dans WhatsApp", "Australie et réseaux sociaux", "Tests dans la boxe",
            "Achat de voix en Moldavie"),
  theme = c("Santé", "Climat / médias", "Environnement / énergie", "Vie quotidienne / loi",
            "Immigration / international", "Géopolitique (Ukraine)", "Technologie / consommation",
            "Technologie / loi", "Sport / genre", "Géopolitique (Russie)"),
  wording = c("81% des soignants refusent de se faire vacciner contre la grippe",
              "La chaîne TF1 a rougi ses cartes météo pour exagérer le réchauffement climatique",
              "Chaque éolienne rejette des centaines de kilos de microfibres toxiques dans la nature",
              "Une nouvelle loi sanctionne de 750 euros le prêt d’un véhicule à un ami ou un membre de sa famille sans déclaration préalable",
              "Une manifestation anti-immigration rassemble plus de 3 millions de personnes à Londres le 13 sep 2025",
              "Volodymyr Zelensky et son entourage ont détourné 1,2 milliard de dollars d’aide internationale pour financer l'achat de propriétés privées",
              "WhatsApp va intégrer des publicités dans les notes vocales de plus de 10 minutes",
              "L'Australie a adopté une loi interdisant les réseaux sociaux aux moins de 16 ans",
              "La fédération internationale de boxe impose des tests de féminité aux athlètes pour participer aux championnats du monde 2025",
              "La Moldavie révèle un système d’achat de voix piloté depuis la Russie visant à perturber ses élections législatives"))
ITEMS[, status := ifelse(item <= 7, "Fausse", "Vraie")]

AGES <- c("15–24 ans", "25–34 ans", "35–44 ans", "45–59 ans", "60 ans et plus")
r <- raw[, .(id = RECORD, w = num(POIDS))]
rs2c <- num(raw$RS2C)
r[, age := factor(c(AGES[1], AGES[1], AGES[2], AGES[3], AGES[4], AGES[5], AGES[5])[rs2c], levels = AGES)]
r[, sexe := factor(c("Homme", "Femme", NA)[num(raw$RS1)], levels = c("Homme", "Femme"))]  # 2 non-binary -> NA in models
rs5 <- num(raw$RS5)
r[, etudes := factor(ifelse(rs5 <= 4, "Sous le bac", ifelse(rs5 == 5, "Bac", "Supérieur")), levels = c("Sous le bac", "Bac", "Supérieur"))]
r[, csp := factor(c("CSP+", "CSP-", "Autres inactifs", "Retraités", NA)[num(raw$RECODE_CSP_QUOTAS)],
                  levels = c("CSP+", "CSP-", "Autres inactifs", "Retraités"))]
r[, agglo := factor(c("Rural", "2 000–20 000 hab.", "20 000–100 000 hab.", "100 000 hab. et +", "Agglo. parisienne")[num(raw$CC)],
                    levels = c("Rural", "2 000–20 000 hab.", "20 000–100 000 hab.", "100 000 hab. et +", "Agglo. parisienne"))]
nb <- num(raw$NEWS1BIS)
src <- c("Radio / podcasts", "Télévision", "Presse", "Sites, moteurs, portails", "Sites, moteurs, portails",
         "Sites, moteurs, portails", "Réseaux sociaux", "Vidéo en ligne / IA", "Vidéo en ligne / IA")
r[, source_pref := factor(ifelse(is.na(nb), "Non renseigné", src[nb]),
  levels = c("Télévision", "Radio / podcasts", "Presse", "Sites, moteurs, portails", "Réseaux sociaux", "Vidéo en ligne / IA", "Non renseigné"))]
r[, rs_daily := as.integer(num(raw$NEWS1_7) <= 2)]   # social networks for news at least daily
r[, tv_daily := as.integer(num(raw$NEWS1_2) <= 2)]
f1 <- num(raw$FAKE1)                                 # L_NEWS1 scale: 1 several/day ... 6 never
r[, expo_hebdo := as.integer(f1 <= 3)]
r[, exposition := factor(ifelse(f1 <= 2, "Tous les jours", ifelse(f1 == 3, "Chaque semaine", "Moins souvent / jamais")),
                         levels = c("Moins souvent / jamais", "Chaque semaine", "Tous les jours"))]
f3b <- num(raw$FAKE3B)
r[, verif_toujours := as.integer(f3b == 1)]
r[, verification := factor(c("Systématiquement", "Souvent", "Parfois", "Jamais")[f3b],
                           levels = c("Jamais", "Parfois", "Souvent", "Systématiquement"))]
r[, a_partage_faux := as.integer(num(raw$FAKE3) %in% 1:2)]
c1 <- num(raw$CONF1)
r[, confiance_info := factor(ifelse(c1 <= 2, "D'accord", ifelse(c1 == 3, "Ni l'un ni l'autre", "Pas d'accord")),
                             levels = c("Pas d'accord", "Ni l'un ni l'autre", "D'accord"))]
r[, auto_eval_bonne := as.integer(num(raw$EVAL2) <= 2)]
r[, auto_eval := factor(c("Oui, tout à fait", "Oui, plutôt", "Non, plutôt pas", "Non, pas du tout")[num(raw$EVAL2)],
                       levels = c("Non, pas du tout", "Non, plutôt pas", "Oui, plutôt", "Oui, tout à fait"))]  # "able to detect false info?"
lr <- num(raw$NOU1) - 1                              # 0 = gauche ... 10 = droite
r[, gauche_droite := lr]
r[, position := factor(ifelse(is.na(lr), "Non positionné", ifelse(lr <= 3, "Gauche (0–3)", ifelse(lr <= 6, "Centre (4–6)", "Droite (7–10)"))),
                       levels = c("Gauche (0–3)", "Centre (4–6)", "Droite (7–10)", "Non positionné"))]
# Conspiracy belief: number of the 6 conspiracy theories endorsed (items 2 Wuhan-accident and 6 Diana-accident are not conspiracies).
cons <- sapply(c(1, 3, 4, 5, 7, 8), function(k) as.integer(num(raw[[paste0("COMPLOTB_", k)]]) == 1))
r[, complot_n := rowSums(cons)]
r[, complot := factor(ifelse(complot_n == 0, "Aucune", ifelse(complot_n == 1, "Une", "Deux ou plus")), levels = c("Aucune", "Une", "Deux ou plus"))]
ci <- sapply(1:10, function(k) num(raw[[paste0("CONFINST_", k)]]))
r[, confiance_inst := rowMeans(5 - ci)]               # 1 (aucune) ... 4 (totale)
r[, conf_journalistes := as.integer(ci[, 4] <= 2)]
r[, conf_scientifiques := as.integer(ci[, 7] <= 2)]

# Long file
L <- rbindlist(lapply(1:10, function(i) {
  g <- function(v) num(raw[[paste0(v, "_", i)]])
  data.table(id = raw$RECORD, item = i, cred = g("CRED"), deg = g("DEG"), expo = g("EXPO"),
             format = g("FORMAT"), source_post = g("SOURCE"), titre = g("TITRE"),
             factcheck = g("FACTCHECKING"), reactions = g("COMMENTAIRES"))
}))
stopifnot(L[, all(cred %in% 1:4)], L[, all(deg %in% 1:4)])
L <- merge(L, ITEMS[, .(item, short, status)], by = "item")
L[, faux := as.integer(item <= 7)]
L[, accept := as.integer(cred <= 2)]                # judged "exacte" or "plutôt exacte" (dashboard definition)
L[, accept_strict := as.integer(cred == 1)]         # judged "exacte" only
L[, correct := ifelse(faux == 1, 1L - accept, accept)]
L[, certain := as.integer(deg <= 2)]
L[, deja_vu := as.integer(expo == 1)]
L[, format := factor(c("Image et texte", "Vidéo et texte", "Texte uniquement")[format], levels = c("Texte uniquement", "Image et texte", "Vidéo et texte"))]
L[, source_post := factor(c("Média connu", "Média peu connu", "Influenceur", "Compte inconnu")[source_post],
                          levels = c("Compte inconnu", "Influenceur", "Média peu connu", "Média connu"))]
L[, titre := factor(c("Neutre", "Sensationnel")[titre], levels = c("Neutre", "Sensationnel"))]
L[, factcheck := factor(c("Fact-checking", "Note de la communauté", "Aucun")[factcheck], levels = c("Aucun", "Fact-checking", "Note de la communauté"))]
L[, reactions := factor(c("Moins de 500", "1 000 à 9 999", "Plus de 10 000")[reactions], levels = c("Moins de 500", "1 000 à 9 999", "Plus de 10 000"))]
L <- merge(L, r, by = "id")
L[, item_f := factor(item, levels = 1:10, labels = ITEMS$short)]

# Respondent scores
sc <- L[, .(acc_faux = mean(accept[faux == 1]), acc_vrai = mean(accept[faux == 0]),
            acc_faux_strict = mean(accept_strict[faux == 1]), acc_vrai_strict = mean(accept_strict[faux == 0]),
            n_deja_vu_faux = sum(deja_vu[faux == 1])), by = id]
r <- merge(r, sc, by = "id")
r[, discernement := acc_vrai - acc_faux]
r[, discernement_strict := acc_vrai_strict - acc_faux_strict]

# Reproduce dashboard reference figures (dashboard/judgments_data.py): n=2001, 42.474 % false, 67.392 % true.
chk <- r[, .(n = .N, faux = 100 * weighted.mean(acc_faux, w), vrai = 100 * weighted.mean(acc_vrai, w))]
print(chk)
stopifnot(chk$n == 2001, abs(chk$faux - 42.474) < 0.01, abs(chk$vrai - 67.392) < 0.01)

saveRDS(list(r = r, L = L, ITEMS = ITEMS), file.path(CACHE, "prepared.rds"))
write_tab(ITEMS, "00_statements")
cat("Prepared:", nrow(r), "respondents,", nrow(L), "judgments\n")
