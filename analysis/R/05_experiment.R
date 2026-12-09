# Embedded experiment: each post's presentation was randomised per respondent -> causal effects of presentation.
source("analysis/R/00_setup.R")
P <- readRDS(file.path(CACHE, "prepared.rds")); L <- P$L; ITEMS <- P$ITEMS

L[, `:=`(img = as.integer(format == "Image et texte"), vid = as.integer(format == "Vidéo et texte"),
         infl = as.integer(source_post == "Influenceur"), mpc = as.integer(source_post == "Média peu connu"),
         mc = as.integer(source_post == "Média connu"), sens = as.integer(titre == "Sensationnel"),
         fc = as.integer(factcheck == "Fact-checking"), cn = as.integer(factcheck == "Note de la communauté"),
         r1k = as.integer(reactions == "1 000 à 9 999"), r10k = as.integer(reactions == "Plus de 10 000"),
         vrai = 1L - faux, y = 100 * accept)]
TREAT <- c(img = "Image et texte (vs texte seul)", vid = "Vidéo et texte (vs texte seul)",
           infl = "Influenceur (vs compte inconnu)", mpc = "Média peu connu (vs compte inconnu)", mc = "Média connu (vs compte inconnu)",
           sens = "Titre sensationnel (vs neutre)", fc = "Bandeau fact-checking (vs aucun)", cn = "Note de la communauté (vs aucune)",
           r1k = "1 000 à 9 999 réactions (vs < 500)", r10k = "Plus de 10 000 réactions (vs < 500)")

# ---- 1. Balance: does the assigned presentation predict who the respondent is? (it should not) ----
COV <- "age + sexe + etudes + csp + agglo + position + complot + verification + source_pref"
B <- L[!is.na(sexe) & !is.na(csp)]
bal <- rbindlist(lapply(names(TREAT), function(t) {
  D <- B[if (t %in% c("fc", "cn")) item %in% c(1:6, 10) else if (t %in% c("mpc", "mc")) item >= 8 else TRUE]
  m <- feols(as.formula(paste(t, "~", COV, "| item_f")), D, cluster = ~id)
  w <- wald(m, print = FALSE)
  data.table(traitement = TREAT[[t]], F = w$stat, p_joint = w$p, n_obs = nobs(m))
}))
bal[, p_bh := p.adjust(p_joint, "BH")]
write_tab(bal, "05_balance")
print(bal)
# Assignment shares per statement (cells were not exactly equal; probabilities may differ by statement -> statement FE everywhere)
shares <- rbindlist(lapply(c("format", "source_post", "titre", "factcheck", "reactions"), function(v)
  L[, .N, by = .(item, short, niveau = as.character(get(v)))][, .(item, short, facteur = v, niveau, N, part = N / sum(N)), by = item][, -1]))
write_tab(shares, "05_assignment_shares")

# ---- 2. Main effects (linear probability, points; statement FE; weights; SE clustered by respondent) ----
RHS_F <- "img + vid + infl + sens + fc + cn + r1k + r10k"
RHS_T <- "img + vid + infl + mpc + mc + sens + r1k + r10k"
tidy <- function(m, sample, spec) {
  ct <- coeftable(m); ci <- confint(m)
  data.table(echantillon = sample, spec = spec, term = rownames(ct), estimate = ct[, 1], lo = ci[, 1], hi = ci[, 2], p = ct[, 4], n_obs = nobs(m))
}
F_ <- L[faux == 1]; T_ <- L[faux == 0]
mods <- list(
  tidy(feols(as.formula(paste("y ~", RHS_F, "| item_f")), F_, weights = ~w, cluster = ~id), "Fausses (7)", "EF publication"),
  tidy(feols(as.formula(paste("y ~", RHS_F, "| item_f + id")), F_, weights = ~w, cluster = ~id), "Fausses (7)", "EF publication + répondant"),
  tidy(feols(as.formula(paste("y ~", RHS_T, "| item_f")), T_, weights = ~w, cluster = ~id), "Vraies (3)", "EF publication"),
  tidy(feols(as.formula(paste("y ~", RHS_T, "| item_f + id")), T_, weights = ~w, cluster = ~id), "Vraies (3)", "EF publication + répondant"),
  tidy(feols(as.formula(paste("y ~ fc + cn +", sub("mpc \\+ mc \\+ ", "mpc + mc + ", RHS_T))), L[item == 10], weights = ~w, vcov = "hetero"),
       "Vraie n°10 (Moldavie)", "Item 10 seul"))
EX <- rbindlist(mods)[term != "(Intercept)"]
EX[, traitement := TREAT[term]]
write_tab(EX, "05_effects")
print(EX[spec != "EF publication + répondant", .(echantillon, traitement, est = round(estimate, 1), lo = round(lo, 1), hi = round(hi, 1), p = signif(p, 2))])

# Minimum detectable effect (80 % power, 5 % two-sided test): about 2.8 x standard error of the main estimate on false posts
mde <- EX[spec == "EF publication" & echantillon == "Fausses (7)"]
d_ <- L[faux == 1]
mde[, `:=`(se = (hi - lo) / (2 * qnorm(0.975)))]
mde[, `:=`(effet_minimal_detectable = (qnorm(0.975) + qnorm(0.80)) * se,
           n_jugements_traites = sapply(term, function(t) sum(d_[[t]] == 1)))]
write_tab(mde[, .(traitement, term, estimate, lo, hi, p, se, effet_minimal_detectable, n_jugements_traites)], "05_mde")
print(mde[, .(traitement, est = round(estimate, 1), mde = round(effet_minimal_detectable, 1))])

# ---- 3. Discernment: does the effect differ between false and true posts? (stacked, difference = effect on true minus on false) ----
common <- c("img", "vid", "infl", "sens", "fc", "cn", "r1k", "r10k")
ms <- feols(as.formula(paste("y ~", paste(common, collapse = " + "), "+", paste0(common, ":vrai", collapse = " + "), "+ mpc + mc | item_f")),
            L, weights = ~w, cluster = ~id)
ct <- coeftable(ms); ci <- confint(ms); k <- paste0(common, ":vrai")
DIS <- data.table(traitement = TREAT[common], effet_vrai_moins_faux = ct[k, 1], lo = ci[k, 1], hi = ci[k, 2], p = ct[k, 4])
write_tab(DIS, "05_discernment_difference")
print(DIS)

# ---- 4. Heterogeneity: fact-check banner (false items 1-6, the only feature with a clear effect) and sensational title ----
L[, `:=`(jeune = factor(ifelse(age == "15–24 ans", "15–24 ans", "25 ans et plus")),
         complot2 = factor(ifelse(complot == "Deux ou plus", "2+ théories", "0–1 théorie")),
         pol = position, etud = etudes,
         verif = factor(ifelse(verification == "Systématiquement", "Vérifie systématiquement", "Pas systématiquement")))]
GRP <- c(jeune = "Âge", complot2 = "Complotisme", pol = "Politique", etud = "Études", verif = "Vérification")
het <- list(); hlab <- list()
for (tr in c("fc", "sens")) for (g in names(GRP)) {
  D <- L[faux == 1 & (tr == "sens" | item <= 6)]
  if (g == "pol") D <- D[pol != "Non positionné"][, pol := droplevels(pol)]
  oth <- paste(setdiff(c("img", "vid", "infl", "sens", "fc", "cn", "r1k", "r10k"), tr), collapse = " + ")
  m_by <- feols(as.formula(paste0("y ~ i(", g, ", ", tr, ") + ", oth, " | item_f^", g)), D, weights = ~w, cluster = ~id)
  m_int <- feols(as.formula(paste0("y ~ ", tr, " + i(", g, ", ", tr, ", ref = '", levels(D[[g]])[1], "') + ", oth, " | item_f^", g)), D, weights = ~w, cluster = ~id)
  ct <- coeftable(m_by); ci <- confint(m_by); rows <- grep(paste0("^", g, "::"), rownames(ct))
  hlab[[paste(tr, g)]] <- data.table(traitement = tr, dimension = GRP[[g]], groupe = sub(paste0("^", g, "::(.*):", tr, "$"), "\\1", rownames(ct)[rows]),
                                     effet = ct[rows, 1], lo = ci[rows, 1], hi = ci[rows, 2], p = ct[rows, 4])
  het[[paste(tr, g)]] <- data.table(traitement = tr, dimension = GRP[[g]], p_difference_entre_groupes = wald(m_int, keep = paste0("^", g, "::"), print = FALSE)$p)
}
HB <- rbindlist(hlab); HT <- rbindlist(het)
HT[, p_bh := p.adjust(p_difference_entre_groupes, "BH")]
write_tab(HB, "05_heterogeneity_by_group"); write_tab(HT, "05_heterogeneity_tests")
print(HT); print(HB[traitement == "fc"])

# Label effect by statement (items 1-6) and per-statement joint test
ml <- feols(y ~ i(item_f, fc) + i(item_f, cn) + img + vid + infl + sens + r1k + r10k | item_f, L[item <= 6], weights = ~w, cluster = ~id)
ct <- coeftable(ml); ci <- confint(ml)
LBI <- data.table(term = rownames(ct), estimate = ct[, 1], lo = ci[, 1], hi = ci[, 2], p = ct[, 4])[grepl("^item_f::", term)]
LBI[, `:=`(short = sub("^item_f::(.*):(fc|cn)$", "\\1", term), label = ifelse(grepl(":fc$", term), "Fact-checking", "Note de la communauté"))]
# Does each label's effect differ between statements? (joint test, one per label type)
oth_lab <- "img + vid + infl + sens + r1k + r10k"
p_het <- sapply(c(fc = "fc", cn = "cn"), function(t) {
  o <- setdiff(c("fc", "cn"), t)
  m <- feols(as.formula(paste0("y ~ ", t, " + i(item_f, ", t, ", ref = 'Soignants et vaccination') + ", o, " + ", oth_lab, " | item_f")),
             L[item <= 6], weights = ~w, cluster = ~id)
  wald(m, keep = "^item_f::", print = FALSE)$p
})
LBI[, p_heterogeneite_entre_publications := ifelse(label == "Fact-checking", p_het[["fc"]], p_het[["cn"]])]
# 12 per-statement tests (6 statements x 2 labels): Benjamini-Hochberg correction
LBI[, q_bh := p.adjust(p, "BH")]
print(LBI[, .(short, label, est = round(estimate, 1), p = signif(p, 2), q_bh = signif(q_bh, 2), p_het = signif(p_heterogeneite_entre_publications, 2))])
write_tab(LBI, "05_label_effect_by_statement")

# Fact-check vs community note: same effect?
m_fn <- feols(y ~ fc + cn + img + vid + infl + sens + r1k + r10k | item_f, F_, weights = ~w, cluster = ~id)
t_fn <- data.table(comparaison = "Fact-checking moins note de la communauté (fausses)",
                   difference = coef(m_fn)[["fc"]] - coef(m_fn)[["cn"]],
                   p = 2 * pnorm(-abs((coef(m_fn)[["fc"]] - coef(m_fn)[["cn"]]) /
                                     sqrt(vcov(m_fn)["fc", "fc"] + vcov(m_fn)["cn", "cn"] - 2 * vcov(m_fn)["fc", "cn"]))))
write_tab(t_fn, "05_factcheck_vs_note"); print(t_fn)

# ---- Figure 6: effects on false and true posts side by side ----
d6 <- EX[spec %in% c("EF publication", "Item 10 seul")]
d6 <- d6[!(echantillon == "Vraie n°10 (Moldavie)" & !term %in% c("fc", "cn"))]
d6[, cible := ifelse(echantillon == "Fausses (7)", "Publications fausses", "Publications vraies")]
d6[, traitement := factor(traitement, levels = rev(TREAT))]
p6 <- ggplot(d6, aes(estimate, traitement, colour = cible)) +
  geom_vline(xintercept = 0, colour = CONNECTOR) +
  geom_errorbar(aes(xmin = lo, xmax = hi), orientation = "y", width = 0, linewidth = 0.5, position = position_dodge(width = 0.55)) +
  geom_point(size = 2.4, position = position_dodge(width = 0.55)) +
  scale_colour_manual(values = c("Publications fausses" = FALSE_COL, "Publications vraies" = TRUE_COL), name = NULL) +
  labs(title = "Ce que change la présentation d'une publication (expérience aléatoire)",
       subtitle = "Effet causal sur la part jugeant la publication exacte, en points (IC à 95 %). Étiquettes vraies : publication n°10 seulement",
       x = "points de pourcentage", y = NULL,
       caption = paste(SOURCE_CAPTION, "\nPrésentation tirée au sort pour chaque répondant et chaque publication. Régression linéaire pondérée, effets fixes publication,\nerreurs groupées par répondant.")) +
  theme_arcom(10)
save_fig(p6, "fig6_experiment_effects", 10, 5.8)

# Figure 7: label effect by group (false items 1-6)
d7 <- HB[traitement == "fc"]
d7[, dimension := factor(dimension, levels = GRP)]
d7 <- merge(d7, HT[traitement == "fc", .(dimension, p_difference_entre_groupes)], by = "dimension")
d7[, facette := factor(sprintf("%s (différence entre groupes : p = %.2f)", dimension, p_difference_entre_groupes))]
d7[, facette := factor(facette, levels = unique(facette[order(dimension)]))]
p7 <- ggplot(d7, aes(effet, groupe)) +
  geom_vline(xintercept = 0, colour = CONNECTOR) +
  geom_errorbar(aes(xmin = lo, xmax = hi), orientation = "y", width = 0, colour = NEUTRAL, linewidth = 0.5) +
  geom_point(colour = NEUTRAL, size = 2.4) +
  facet_wrap(~facette, ncol = 1, scales = "free_y") +
  labs(title = "Effet du bandeau de fact-checking selon le profil : aucune différence nette entre groupes",
       subtitle = "Effet causal du bandeau (vs aucune étiquette) sur l'acceptation des publications fausses n°1 à 6, en points (IC à 95 %)",
       x = "points de pourcentage", y = NULL, caption = SOURCE_CAPTION) +
  theme_arcom(10) + theme(strip.text = element_text(hjust = 0, face = "bold"))
save_fig(p7, "fig7_label_effect_by_group", 9, 8)
