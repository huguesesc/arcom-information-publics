# Who accepts false posts? Survey-weighted regressions (respondent level) and statement x characteristic interactions.
source("analysis/R/00_setup.R")
P <- readRDS(file.path(CACHE, "prepared.rds")); r <- P$r; L <- P$L; ITEMS <- P$ITEMS

# Same sample in every spec: drop 2 non-binary (no sex category) and 18 "NSP" CSP.
R <- r[!is.na(sexe) & !is.na(csp)]
R[, `:=`(y_faux = 100 * acc_faux, y_vrai = 100 * acc_vrai, y_disc = 100 * discernement)]
des <- svydesign(ids = ~1, weights = ~w, data = R)
OUTCOMES <- c(y_faux = "Acceptation des fausses (pts)", y_vrai = "Acceptation des vraies (pts)", y_disc = "Discernement (pts)")
BLOCKS <- list(demo = c("sexe", "etudes", "csp", "agglo"),
               habits = c("source_pref", "rs_daily", "tv_daily", "exposition", "verification"),
               attitudes = c("confiance_info", "position", "complot", "confiance_inst"))
SPECS <- list(S1 = "age", S2 = c("age", BLOCKS$demo), S3 = c("age", BLOCKS$demo, BLOCKS$habits),
              S4 = c("age", unlist(BLOCKS)))
SPEC_LAB <- c(S1 = "S1 âge seul", S2 = "S2 + socio-démo", S3 = "S3 + habitudes d'info", S4 = "S4 + attitudes")

fits <- list(); coefs <- list(); tests <- list()
for (y in names(OUTCOMES)) for (s in names(SPECS)) {
  m <- svyglm(as.formula(paste(y, "~", paste(SPECS[[s]], collapse = " + "))), design = des)
  fits[[paste(y, s)]] <- m
  ct <- summary(m)$coefficients; ci <- confint(m)
  coefs[[paste(y, s)]] <- data.table(outcome = y, spec = s, term = rownames(ct), estimate = ct[, 1], se = ct[, 2],
                                     lo = ci[, 1], hi = ci[, 2], p = ct[, 4])
  # Joint (Wald) tests: does the whole block of categories matter?
  for (v in intersect(c("age", "source_pref", "exposition", "verification", "rs_daily", "tv_daily", "position", "complot", "etudes", "csp"), SPECS[[s]])) {
    t <- regTermTest(m, as.formula(paste0("~", v)))
    tests[[paste(y, s, v)]] <- data.table(outcome = y, spec = s, variable = v, F = as.numeric(t$Ftest), df = t$df, p = as.numeric(t$p))
  }
}
CO <- rbindlist(coefs); TE <- rbindlist(tests)
write_tab(CO, "04_respondent_coefficients")
write_tab(TE, "04_respondent_joint_tests")

# H2: 15-24 vs 25-34 (age reference = 15-24, so the "25-34" coefficient IS the gap 25-34 minus 15-24).
H2 <- merge(CO[term == "age25–34 ans", .(outcome, spec, ecart_25_34_moins_15_24 = estimate, lo, hi, p)],
            TE[variable == "age", .(outcome, spec, p_age_joint = p)], by = c("outcome", "spec"))
write_tab(H2, "04_h2_young_vs_25_34")
print(H2)

fmt <- function(e, lo, hi, p) sprintf("%.1f [%.1f; %.1f]%s", e, lo, hi, ifelse(p < .001, "***", ifelse(p < .01, "**", ifelse(p < .05, "*", ""))))
# H3 without possible "bad controls": each news-habit variable with socio-demographics only (S2 + that variable),
# next to the full model S4 (which also holds attitudes fixed, though attitudes may partly result from news diet).
H3V <- c(source_pref = "Source d'info préférée (réf. télévision)", exposition = "Exposition déclarée (réf. moins souvent / jamais)",
         verification = "Vérifie avant de partager (réf. jamais)", rs_daily = "Réseaux sociaux chaque jour (réf. non)",
         tv_daily = "Télévision chaque jour (réf. non)")
h3 <- rbindlist(lapply(names(H3V), function(v) rbindlist(lapply(names(OUTCOMES), function(y) {
  m <- svyglm(as.formula(paste(y, "~", paste(c(SPECS$S2, v), collapse = " + "))), design = des)
  ct <- summary(m)$coefficients; ci <- confint(m); k <- grep(paste0("^", v), rownames(ct))
  s2 <- data.table(term = rownames(ct)[k], est_S2 = ct[k, 1], lo_S2 = ci[k, 1], hi_S2 = ci[k, 2], p_S2 = ct[k, 4])
  s4 <- CO[spec == "S4" & outcome == y & startsWith(term, v), .(term, est_S4 = estimate, lo_S4 = lo, hi_S4 = hi, p_S4 = p)]
  cbind(data.table(variable = H3V[[v]], outcome = y), merge(s2, s4, by = "term", sort = FALSE))
}))))
h3[, modalite := sub("^(source_pref|exposition|verification)", "", term)]
h3[term %in% c("rs_daily", "tv_daily"), modalite := "Oui"]
h3[, ecart_S2_moins_S4 := est_S2 - est_S4]
write_tab(h3, "04_h3_s2_vs_s4")
h3md <- h3[, .(Variable = variable, `Modalité` = modalite, Mesure = OUTCOMES[outcome],
               `Socio-démo seulement (S2)` = fmt(est_S2, lo_S2, hi_S2, p_S2), `Modèle complet (S4)` = fmt(est_S4, lo_S4, hi_S4, p_S4))]
writeLines(c("# H3 : habitudes d'information, avec et sans contrôle des attitudes", "",
             paste("Écarts en points, IC à 95 %. * p<0,05 ** p<0,01 *** p<0,001. S2 = la variable + âge, sexe, études, CSP, agglomération.",
                   "S4 = toutes les habitudes + attitudes (complotisme, politique, confiance). Les attitudes peuvent être en partie une",
                   "conséquence des habitudes d'information : S4 risque donc de sous-estimer leur lien, S2 de le surestimer.",
                   "Modèle intermédiaire S3 (toutes les habitudes, sans attitudes) : 04_respondent_coefficients.csv."), "",
             md_table(h3md)), file.path(TAB, "04_h3_s2_vs_s4.md"))
print(h3[outcome == "y_faux", .(term, s2 = round(est_S2, 1), s4 = round(est_S4, 1))])

# Markdown regression tables (S2 and S4, all three outcomes)
md <- c("# Régressions pondérées au niveau du répondant (svyglm)", "",
        paste0("Coefficients en points de pourcentage, IC à 95 % entre crochets. * p<0,05 ** p<0,01 *** p<0,001. n = ", nrow(R),
               " (hors 2 non-binaires et 18 CSP NSP). Références : 15–24 ans, Homme, Sous le bac, CSP+, Rural, Télévision,",
               " exposition « moins souvent/jamais », vérifie « jamais », pas d'accord (confiance info), Gauche, aucune théorie du complot."), "")
for (s in c("S2", "S4")) {
  w <- dcast(CO[spec == s, .(term, outcome, v = fmt(estimate, lo, hi, p))], term ~ outcome, value.var = "v")
  w <- w[match(unique(CO[spec == s]$term), term)]
  setnames(w, names(OUTCOMES), OUTCOMES)
  md <- c(md, paste("##", SPEC_LAB[[s]]), "", md_table(w), "")
}
writeLines(md, file.path(TAB, "04_respondent_models.md"))

# Figure 4: adjusted gaps (full model S4) for false acceptance and discernment
lab_term <- function(t) {
  for (v in c("age", "sexe", "etudes", "csp", "agglo", "source_pref", "exposition", "verification", "confiance_info", "position", "complot"))
    t <- sub(paste0("^", v), "", t)
  t <- sub("^rs_daily$", "Réseaux sociaux chaque jour", t); t <- sub("^tv_daily$", "Télévision chaque jour", t)
  sub("^confiance_inst$", "Confiance institutions (+1 sur 4)", t)
}
KEEP <- c("age", "etudes", "source_pref", "exposition", "verification", "position", "complot")
FAM <- c(age = "Âge (réf. 15–24)", etudes = "Études (réf. sous le bac)", source_pref = "Source préférée (réf. télévision)",
         exposition = "Exposition déclarée (réf. moins souvent)", verification = "Vérifie avant de partager (réf. jamais)",
         position = "Politique (réf. gauche)", complot = "Théories du complot (réf. aucune)")
d4 <- CO[spec == "S4" & outcome %in% c("y_faux", "y_disc") & term != "(Intercept)"]
d4[, famille := NA_character_]
for (v in KEEP) d4[startsWith(term, v), famille := FAM[[v]]]
d4 <- d4[!is.na(famille)]
d4[, `:=`(label = lab_term(term), famille = factor(famille, levels = FAM),
          outcome = factor(OUTCOMES[outcome], levels = OUTCOMES[c("y_faux", "y_disc")]))]
d4[, label := factor(label, levels = rev(unique(label)))]
p4 <- ggplot(d4, aes(estimate, label)) +
  geom_vline(xintercept = 0, colour = CONNECTOR) +
  geom_errorbar(aes(xmin = lo, xmax = hi), orientation = "y", width = 0, colour = NEUTRAL, linewidth = 0.5) +
  geom_point(colour = NEUTRAL, size = 2) +
  facet_grid(famille ~ outcome, scales = "free_y", space = "free_y", switch = "y") +
  labs(title = "À profil égal, l'esprit complotiste et la politique comptent plus que l'âge",
       subtitle = "Écart par rapport au groupe de référence, en points, toutes autres caractéristiques égales (IC à 95 %)",
       x = "points de pourcentage", y = NULL,
       caption = paste(SOURCE_CAPTION, "\nRégression pondérée (svyglm), modèle complet S4, n =", nrow(R), ".")) +
  theme_arcom(10) + theme(strip.placement = "outside", strip.text.y.left = element_text(angle = 0, hjust = 1, face = "bold"),
                          panel.spacing.y = unit(0.6, "lines"))
save_fig(p4, "fig4_adjusted_gaps", 10, 9)

# ---- Item level: does a characteristic's gap depend on the statement? ----
LL <- L[!is.na(sexe) & !is.na(csp)]
CONTRASTS <- list(
  list(v = "position", lev = "Droite (7–10)", ref = "Gauche (0–3)", lab = "Droite vs gauche"),
  list(v = "complot", lev = "Deux ou plus", ref = "Aucune", lab = "2+ théories du complot vs aucune"),
  list(v = "verification", lev = "Systématiquement", ref = "Jamais", lab = "Vérifie systématiquement vs jamais"),
  list(v = "age", lev = "15–24 ans", ref = "25–34 ans", lab = "15–24 ans vs 25–34 ans"),
  list(v = "source_pref", lev = "Réseaux sociaux", ref = "Télévision", lab = "Réseaux sociaux vs télévision (source préférée)"))
# Politically coded false claims, fixed before looking at results: TF1 climate maps, wind turbines, London march, Zelensky.
# Sensitivity: also count the health-workers' vaccination claim (item 1) as politicised.
POL_DEFS <- list("Principale (2, 3, 5, 6)" = c(2, 3, 5, 6), "Sensibilité (+ vaccination : 1, 2, 3, 5, 6)" = c(1, 2, 3, 5, 6))
per_item <- list(); het <- list()
for (k in CONTRASTS) {
  ctrl <- setdiff(c("age", "sexe", "etudes", "csp", "agglo"), k$v)
  D <- copy(LL)[get(k$v) %in% c(k$lev, k$ref)]       # compare the two groups only
  D[, d := as.integer(get(k$v) == k$lev)]
  cf <- paste(ctrl, collapse = " + ")
  m_ps <- feols(as.formula(paste("accept ~ i(item_f, d) +", cf, "| item_f")), D, weights = ~w, cluster = ~id)
  ct <- coeftable(m_ps); ci <- confint(m_ps); rows <- grep("^item_f::", rownames(ct))
  per_item[[k$lab]] <- data.table(contraste = k$lab, short = sub("^item_f::(.*):d$", "\\1", rownames(ct)[rows]),
    ecart = 100 * ct[rows, 1], lo = 100 * ci[rows, 1], hi = 100 * ci[rows, 2], p = ct[rows, 4],
    n_groupe = uniqueN(D[d == 1, id]), n_ref = uniqueN(D[d == 0, id]))
  DF <- D[faux == 1]
  m_h <- feols(as.formula(paste("accept ~ d + i(item_f, d, ref = 'Soignants et vaccination') +", cf, "| item_f")), DF, weights = ~w, cluster = ~id)
  wh <- wald(m_h, keep = "^item_f::", print = FALSE)
  for (pd in names(POL_DEFS)) {
    DF[, pol := as.integer(item %in% POL_DEFS[[pd]])]
    m_p <- feols(as.formula(paste("accept ~ d + d:pol +", cf, "| item_f")), DF, weights = ~w, cluster = ~id)
    het[[paste(k$lab, pd)]] <- data.table(contraste = k$lab, definition_politisees = pd, p_heterogeneite_7_fausses = wh$p,
      ecart_moyen_fausses = 100 * coef(m_p)[["d"]], supplement_affirmations_politisees = 100 * coef(m_p)[["d:pol"]],
      lo_suppl = 100 * confint(m_p)["d:pol", 1], hi_suppl = 100 * confint(m_p)["d:pol", 2], p_suppl = fixest::pvalue(m_p)[["d:pol"]])
  }
}
PI <- rbindlist(per_item); HE <- rbindlist(het)
PI <- merge(PI, ITEMS[, .(short, item, status)], by = "short")[order(contraste, item)]
write_tab(PI, "04_gap_by_statement")
write_tab(HE, "04_gap_heterogeneity_tests")
print(HE)
print(PI[contraste == "Droite vs gauche", .(short, ecart = round(ecart, 1), lo = round(lo, 1), hi = round(hi, 1), p = signif(p, 2))])

# Figure 5: per-statement gaps for four contrasts
PI[, short := factor(short, levels = rev(ITEMS$short))]
PI[, contraste := factor(contraste, levels = sapply(CONTRASTS, `[[`, "lab"))]
p5 <- ggplot(PI[contraste != CONTRASTS[[5]]$lab], aes(ecart, short, colour = status)) +
  geom_vline(xintercept = 0, colour = CONNECTOR) +
  geom_errorbar(aes(xmin = lo, xmax = hi), orientation = "y", width = 0, linewidth = 0.5) +
  geom_point(size = 2.2) + facet_wrap(~contraste, ncol = 2) +
  scale_colour_manual(values = c(Fausse = FALSE_COL, Vraie = TRUE_COL), name = NULL,
                      labels = c(Fausse = "Publication fausse", Vraie = "Publication vraie")) +
  labs(title = "Droite, complotisme : un surcroît d'adhésion sur presque toutes les publications fausses",
       subtitle = "Écart d'acceptation entre deux groupes, publication par publication, en points (IC à 95 %), à âge, sexe, études, CSP et agglo. égaux",
       x = "points de pourcentage", y = NULL,
       caption = paste(SOURCE_CAPTION, "\nRégression linéaire pondérée, effets fixes publication, erreurs groupées par répondant.")) +
  theme_arcom(10)
save_fig(p5, "fig5_gaps_by_statement", 10, 7)
