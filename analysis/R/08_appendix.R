# Dashboard-ready appendix tables: one tidy CSV per appendix figure, French column names, points/percent, n < 50 masked.
source("analysis/R/00_setup.R")
P <- readRDS(file.path(CACHE, "prepared.rds")); r <- P$r; L <- P$L; ITEMS <- P$ITEMS
APX <- file.path(OUT, "appendix"); dir.create(APX, showWarnings = FALSE)
rd <- function(x, d = 1) round(x, d)
put <- function(x, name) fwrite(x, file.path(APX, paste0(name, ".csv")), bom = TRUE)
tab <- function(name) fread(file.path(TAB, paste0(name, ".csv")))
MASK <- 50

# 1. Acceptance of each post (fig1)
a1 <- tab("02_acceptance_by_statement")
a1 <- a1[, .(publication_num = item, publication = short, statut = status, theme, enonce = wording, n_repondants = 2001L,
             part_jugee_exacte_pct = rd(100 * accept), ic_bas = rd(100 * lo), ic_haut = rd(100 * hi))]
put(a1, "annexe1_acceptation_par_publication")

# 2. Randomised presentation (fig6) + minimum detectable effect
ex <- tab("05_effects")[spec %in% c("EF publication", "Item 10 seul")]
ex <- ex[!(echantillon == "Vraie n°10 (Moldavie)" & !term %in% c("fc", "cn"))]
L[, `:=`(img = format == "Image et texte", vid = format == "Vidéo et texte", infl = source_post == "Influenceur",
         mpc = source_post == "Média peu connu", mc = source_post == "Média connu", sens = titre == "Sensationnel",
         fc = factcheck == "Fact-checking", cn = factcheck == "Note de la communauté",
         r1k = reactions == "1 000 à 9 999", r10k = reactions == "Plus de 10 000")]
ex[, n_jugements_avec_caracteristique := mapply(function(t, e) {
  d <- if (e == "Fausses (7)") L[faux == 1] else if (e == "Vraies (3)") L[faux == 0] else L[item == 10]
  sum(d[[t]]) }, term, echantillon)]
mde <- tab("05_mde")[, .(term, effet_minimal_detectable_points = rd(effet_minimal_detectable))]
ex <- merge(ex, mde[, .(term, effet_minimal_detectable_points, echantillon = "Fausses (7)")], by = c("term", "echantillon"), all.x = TRUE)
a2 <- ex[, .(caracteristique = traitement, publications = echantillon, n_jugements = n_obs, n_jugements_avec_caracteristique,
             effet_points = rd(estimate), ic_bas = rd(lo), ic_haut = rd(hi), p = signif(p, 2), effet_minimal_detectable_points)]
put(a2[order(publications, caracteristique)], "annexe2_experience_presentation")

# 3. Who accepts false posts, all else equal (fig4 = modele S4; S2 rows = news habits with socio-demographic controls only)
co <- tab("04_respondent_coefficients")[outcome %in% c("y_faux", "y_vrai", "y_disc") & term != "(Intercept)"]
FAM <- c(age = "Âge (réf. 15–24 ans)", sexe = "Sexe (réf. homme)", etudes = "Études (réf. sous le bac)", csp = "Catégorie sociale (réf. CSP+)",
         agglo = "Agglomération (réf. rural)", source_pref = "Source préférée (réf. télévision)", rs_daily = "Réseaux sociaux chaque jour",
         tv_daily = "Télévision chaque jour", exposition = "Exposition déclarée (réf. moins souvent / jamais)",
         verification = "Vérifie avant de partager (réf. jamais)", confiance_info = "Confiance dans l'information (réf. pas d'accord)",
         position = "Politique (réf. gauche 0–3)", complot = "Théories du complot approuvées (réf. aucune)",
         confiance_inst = "Confiance dans les institutions (+1 point sur 4)")
fam_of <- function(t) { f <- names(FAM)[sapply(names(FAM), function(v) startsWith(t, v))]; f[which.max(nchar(f))] }
R <- r[!is.na(sexe) & !is.na(csp)]
n_of <- function(t) { v <- fam_of(t); lev <- sub(paste0("^", v), "", t)
  if (v %in% c("rs_daily", "tv_daily")) sum(R[[v]] == 1) else if (v == "confiance_inst") nrow(R) else sum(as.character(R[[v]]) == lev, na.rm = TRUE) }
MES <- c(y_faux = "Acceptation des publications fausses", y_vrai = "Acceptation des publications vraies", y_disc = "Discernement (vraies moins fausses)")
s4 <- co[spec == "S4", .(term, outcome, modele = "S4 : tout (socio-démo, habitudes, attitudes)", estimate, lo, hi, p)]
h3 <- tab("04_h3_s2_vs_s4")[, .(term, outcome, modele = "S2 : socio-démo + cette habitude seulement", estimate = est_S2, lo = lo_S2, hi = hi_S2, p = p_S2)]
a3 <- rbind(s4, h3)
a3[, `:=`(famille = FAM[sapply(term, fam_of)], modalite = sub(paste0("^(", paste(names(FAM), collapse = "|"), ")"), "", term),
          n_repondants = sapply(term, n_of), mesure = MES[outcome])]
a3[modalite == "", modalite := "Oui"]
a3[term == "confiance_inst", modalite := "+1 point"]
a3 <- a3[, .(famille, modalite, mesure, modele, n_repondants, ecart_points = rd(estimate), ic_bas = rd(lo), ic_haut = rd(hi), p = signif(p, 2))]
a3[n_repondants < MASK, c("ecart_points", "ic_bas", "ic_haut", "p") := NA]
put(a3, "annexe3_ecarts_ajustes_par_profil")

# 4. Gaps post by post (fig5)
g <- tab("04_gap_by_statement")
a4 <- g[, .(comparaison = contraste, publication_num = item, publication = short, statut = status, n_groupe, n_reference = n_ref,
            ecart_points = rd(ecart), ic_bas = rd(lo), ic_haut = rd(hi), p = signif(p, 2))][order(comparaison, publication_num)]
a4[pmin(n_groupe, n_reference) < MASK, c("ecart_points", "ic_bas", "ic_haut", "p") := NA]
put(a4, "annexe4_ecarts_par_publication")

# 5. Self-assessed ability vs actual acceptance (fig8)
s <- tab("07_self_assessment_vs_performance")
MES5 <- c(acc_faux = "Acceptation des publications fausses (%)", acc_vrai = "Acceptation des publications vraies (%)",
          discernement = "Discernement (points)")
a5 <- s[, .(reponse_capable_de_detecter = groupe, mesure = MES5[mesure], n_repondants = n, part_population_pct = rd(100 * part),
            valeur = rd(100 * estimate), ic_bas = rd(100 * lo), ic_haut = rd(100 * hi))]
a5[, reponse_capable_de_detecter := factor(reponse_capable_de_detecter, levels = levels(r$auto_eval))]
put(a5[order(mesure, reponse_capable_de_detecter)], "annexe5_auto_evaluation")

stopifnot(all(file.exists(file.path(APX, paste0(c("annexe1_acceptation_par_publication", "annexe2_experience_presentation",
  "annexe3_ecarts_ajustes_par_profil", "annexe4_ecarts_par_publication", "annexe5_auto_evaluation"), ".csv")))))
file.copy(file.path(ROOT, "analysis/appendix_README.md"), file.path(APX, "README.md"), overwrite = TRUE)
cat("Appendix tables written to", APX, "\n")
