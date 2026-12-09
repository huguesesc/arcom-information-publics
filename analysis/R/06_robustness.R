# Robustness: weights, outcome definitions, logit vs linear, multiple testing.
# Note: CRED is a forced 4-point scale (exacte / plutôt exacte / plutôt pas exacte / pas du tout exacte), no "don't know".
source("analysis/R/00_setup.R")
suppressPackageStartupMessages(library(marginaleffects))
P <- readRDS(file.path(CACHE, "prepared.rds")); r <- P$r; L <- P$L

L[, `:=`(belief = (4 - cred) / 3, accept_sure = accept * certain)]   # graded 0..1 belief; accepted AND certain
alt <- L[, .(belief_faux = mean(belief[faux == 1]), belief_vrai = mean(belief[faux == 0]),
             sure_faux = mean(accept_sure[faux == 1]), sure_vrai = mean(accept_sure[faux == 0])), by = id]
R <- merge(r, alt, by = "id")[!is.na(sexe) & !is.na(csp)]
R[, `:=`(disc_strict = 100 * discernement_strict, faux_strict = 100 * acc_faux_strict,
         disc_belief = 100 * (belief_vrai - belief_faux), faux_belief = 100 * belief_faux,
         disc_sure = 100 * (sure_vrai - sure_faux), faux_sure = 100 * sure_faux,
         y_faux = 100 * acc_faux, y_disc = 100 * discernement)]
S2 <- "age + sexe + etudes + csp + agglo"
S4 <- paste(S2, "+ source_pref + rs_daily + tv_daily + exposition + verification + confiance_info + position + complot + confiance_inst")
KEY <- c("age25–34 ans", "etudesSupérieur", "source_prefPresse", "source_prefVidéo en ligne / IA", "expositionTous les jours",
         "verificationSystématiquement", "positionDroite (7–10)", "complotDeux ou plus")

# ---- 1. Respondent level: key coefficients under alternative choices ----
des <- svydesign(ids = ~1, weights = ~w, data = R)
grab <- function(m, variant, y) {
  ct <- summary(m)$coefficients; ci <- confint(m)
  data.table(variante = variant, outcome = y, term = rownames(ct), estimate = ct[, 1], lo = ci[, 1], hi = ci[, 2], p = ct[, 4])[term %in% KEY]
}
rob <- list()
for (y in c("y_faux", "y_disc")) {
  base <- sub("^y_", "", y)
  rob[[length(rob) + 1]] <- grab(svyglm(as.formula(paste(y, "~", S4)), des), "Principal (pondéré, S4)", y)
  rob[[length(rob) + 1]] <- grab(svyglm(as.formula(paste(y, "~", S2)), des), "Contrôles socio-démo seulement (S2)", y)
  um <- lm(as.formula(paste(y, "~", S4)), R)  # unweighted, robust SE
  ct <- lmtest::coeftest(um, vcov = sandwich::vcovHC(um, "HC1")); ci <- lmtest::coefci(um, vcov. = sandwich::vcovHC(um, "HC1"))
  rob[[length(rob) + 1]] <- data.table(variante = "Non pondéré (SE robustes)", outcome = y, term = rownames(ct), estimate = ct[, 1],
                                       lo = ci[, 1], hi = ci[, 2], p = ct[, 4])[term %in% KEY]
  for (alt_y in list(c("strict", "Stricte (« exacte » seulement)"), c("belief", "Échelle graduée 0–1 (4 niveaux)"), c("sure", "Accepté ET certain"))) {
    yy <- paste0(base, "_", alt_y[1]); if (base == "faux") yy <- paste0("faux_", alt_y[1]); if (base == "disc") yy <- paste0("disc_", alt_y[1])
    rob[[length(rob) + 1]] <- grab(svyglm(as.formula(paste(yy, "~", S4)), des), alt_y[2], y)
  }
}
ROB <- rbindlist(rob)
write_tab(ROB, "06_robustness_respondent")
print(dcast(ROB[, .(term, outcome, variante, e = round(estimate, 1))], term + outcome ~ variante, value.var = "e"))
# Means of alternative outcomes (for context)
alt_means <- R[, .(acc_faux = weighted.mean(acc_faux, w), acc_faux_strict = weighted.mean(acc_faux_strict, w),
                   belief_faux = weighted.mean(belief_faux, w), sure_faux = weighted.mean(sure_faux, w),
                   acc_vrai = weighted.mean(acc_vrai, w), acc_vrai_strict = weighted.mean(acc_vrai_strict, w))]
write_tab(alt_means, "06_alternative_outcome_means")

# ---- 2. Item level: logit average marginal effects vs linear (false items) ----
LF <- L[faux == 1 & !is.na(sexe) & !is.na(csp)]
f <- as.formula(paste("accept ~", S4, "| item_f"))
lpm <- feols(f, LF, weights = ~w, cluster = ~id)
lg <- feglm(f, LF, weights = ~w, cluster = ~id, family = binomial)
ame <- as.data.table(avg_slopes(lg, variables = c("age", "etudes", "source_pref", "exposition", "verification", "position", "complot"), wts = "w"))
ame[, term := paste0(term, sub(" - .*$", "", contrast))]
LG <- merge(data.table(term = names(coef(lpm)), lpm = 100 * coef(lpm), lpm_lo = 100 * confint(lpm)[, 1], lpm_hi = 100 * confint(lpm)[, 2]),
            ame[, .(term, logit_ame = 100 * estimate, logit_lo = 100 * conf.low, logit_hi = 100 * conf.high, logit_p = p.value)], by = "term")
write_tab(LG, "06_logit_vs_linear_items")
print(LG[term %in% KEY])

# ---- 3. Experiment: unweighted, logit, strict definition, confident acceptance ----
L[, `:=`(img = as.integer(format == "Image et texte"), vid = as.integer(format == "Vidéo et texte"),
         infl = as.integer(source_post == "Influenceur"), sens = as.integer(titre == "Sensationnel"),
         fc = as.integer(factcheck == "Fact-checking"), cn = as.integer(factcheck == "Note de la communauté"),
         r1k = as.integer(reactions == "1 000 à 9 999"), r10k = as.integer(reactions == "Plus de 10 000"))]
F_ <- L[faux == 1]
fx <- "img + vid + infl + sens + fc + cn + r1k + r10k | item_f"
ex <- function(m, variant, scale = 100) {
  ct <- coeftable(m); ci <- confint(m)
  data.table(variante = variant, term = rownames(ct), estimate = scale * ct[, 1], lo = scale * ci[, 1], hi = scale * ci[, 2], p = ct[, 4])
}
lgx <- feglm(as.formula(paste("accept ~", fx)), F_, weights = ~w, cluster = ~id, family = binomial)
amx <- as.data.table(avg_slopes(lgx, variables = c("fc", "cn", "sens", "infl", "img", "vid", "r1k", "r10k"), wts = "w"))
EXR <- rbind(
  ex(feols(as.formula(paste("accept ~", fx)), F_, weights = ~w, cluster = ~id), "Principal (pondéré, linéaire)"),
  ex(feols(as.formula(paste("accept ~", fx)), F_, cluster = ~id), "Non pondéré"),
  ex(feols(as.formula(paste("accept ~", sub("\\| item_f", "| item_f + id", fx))), F_, weights = ~w, cluster = ~id), "EF répondant en plus"),
  ex(feols(as.formula(paste("accept_strict ~", fx)), F_, weights = ~w, cluster = ~id), "Stricte (« exacte » seulement)"),
  ex(feols(as.formula(paste("accept_sure ~", fx)), F_, weights = ~w, cluster = ~id), "Accepté ET certain"),
  ex(feols(as.formula(paste("certain ~", fx)), F_, weights = ~w, cluster = ~id), "Résultat = se dit certain (quelle que soit la réponse)"),
  amx[, .(variante = "Logit (effets marginaux moyens)", term, estimate = 100 * estimate, lo = 100 * conf.low, hi = 100 * conf.high, p = p.value)])
write_tab(EXR, "06_robustness_experiment")
print(dcast(EXR[, .(term, variante, e = round(estimate, 1))], term ~ variante, value.var = "e"))
print(EXR[term %in% c("fc", "cn"), .(variante, term, est = round(estimate, 1), lo = round(lo, 1), hi = round(hi, 1), p = signif(p, 2))])

# ---- 4. Multiple testing (Benjamini–Hochberg) over the H3 family ----
CO <- fread(file.path(TAB, "04_respondent_coefficients.csv"))
H3 <- CO[spec %in% c("S3", "S4") & grepl("^(source_pref|exposition|verification|rs_daily|tv_daily)", term)]
H3[, q_bh := p.adjust(p, "BH"), by = spec]
H3[, signif_brut := p < 0.05][, signif_bh := q_bh < 0.05]
write_tab(H3, "06_h3_multiple_testing")
print(H3[, .(n_tests = .N, signif_brut = sum(signif_brut), signif_bh = sum(signif_bh)), by = spec])
print(H3[spec == "S4" & signif_bh == TRUE, .(outcome, term, estimate = round(estimate, 1), p = signif(p, 2), q_bh = signif(q_bh, 2))])

# Same correction for the socio-demographic-only version of H3 (S2 + one habit variable at a time, see 04_h3_s2_vs_s4.csv)
H3S2 <- fread(file.path(TAB, "04_h3_s2_vs_s4.csv"))
H3S2[, q_bh_S2 := p.adjust(p_S2, "BH")]
H3S2 <- merge(H3S2, H3[spec == "S4", .(outcome, term, q_bh_S4 = q_bh)], by = c("outcome", "term"), sort = FALSE)
write_tab(H3S2, "06_h3_s2_vs_s4_multiple_testing")
print(H3S2[, .(n_tests = .N, signif_bh_S2 = sum(q_bh_S2 < 0.05), signif_bh_S4 = sum(q_bh_S4 < 0.05))])
