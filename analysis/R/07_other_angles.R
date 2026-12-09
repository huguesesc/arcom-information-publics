# Other angles: (a) "already seen" and belief (illusory truth, observational); (b) overconfidence and certainty.
source("analysis/R/00_setup.R")
P <- readRDS(file.path(CACHE, "prepared.rds")); r <- P$r; L <- P$L; ITEMS <- P$ITEMS

# ---- (a) Already seen -> believed? Within-person comparison (respondent + statement FE). Observational: people may
# "remember" seeing what they already believe, so this is an association, not a causal effect.
L[, `:=`(vu = as.integer(expo == 1), nsp_vu = as.integer(expo == 3), y = 100 * accept)]
seen <- rbindlist(lapply(c("Fausses", "Vraies"), function(s) {
  D <- L[faux == as.integer(s == "Fausses")]
  m0 <- feols(y ~ vu + nsp_vu | item_f, D, weights = ~w, cluster = ~id)
  m1 <- feols(y ~ vu + nsp_vu | item_f + id, D, weights = ~w, cluster = ~id)
  rbind(data.table(publications = s, modele = "EF publication", estimate = coef(m0)[["vu"]], lo = confint(m0)["vu", 1], hi = confint(m0)["vu", 2], p = fixest::pvalue(m0)[["vu"]]),
        data.table(publications = s, modele = "EF publication + répondant (même personne)", estimate = coef(m1)[["vu"]], lo = confint(m1)["vu", 1], hi = confint(m1)["vu", 2], p = fixest::pvalue(m1)[["vu"]]))
}))
write_tab(seen, "07_already_seen_effect"); print(seen)
by_item <- L[, .(deja_vu = weighted.mean(vu, w), accept_si_vu = weighted.mean(accept[vu == 1], w[vu == 1]),
                 accept_si_pas_vu = weighted.mean(accept[expo == 2], w[expo == 2]), n_vu = sum(vu)), by = .(item, short, status)][order(item)]
by_item[n_vu < 50, accept_si_vu := NA]
write_tab(by_item, "07_already_seen_by_statement"); print(by_item)

# ---- (b) Overconfidence: do people who rate themselves good at spotting false news actually do better? ----
des <- svydesign(ids = ~1, weights = ~w, data = r)
oc <- rbindlist(lapply(c("acc_faux", "acc_vrai", "discernement"), function(y) {
  s <- svyby(as.formula(paste0("~", y)), ~auto_eval, des, svymean, vartype = "ci")
  data.table(mesure = y, groupe = as.character(s$auto_eval), estimate = s[[y]], lo = s$ci_l, hi = s$ci_u)
}))
oc <- merge(oc, r[, .(n = .N, part = sum(w) / sum(r$w)), by = .(groupe = as.character(auto_eval))], by = "groupe")
oc[n < 50, c("estimate", "lo", "hi") := NA_real_]
write_tab(oc, "07_self_assessment_vs_performance"); print(oc[order(mesure, groupe)])
# Test: confident (yes) vs not (no), adjusted for socio-demographics
R <- r[!is.na(sexe) & !is.na(csp)][, `:=`(se_dit_capable = as.integer(auto_eval_bonne), y_disc = 100 * discernement, y_faux = 100 * acc_faux)]
d2 <- svydesign(ids = ~1, weights = ~w, data = R)
oct <- rbindlist(lapply(c("y_faux", "y_disc"), function(y) {
  m <- svyglm(as.formula(paste(y, "~ se_dit_capable + age + sexe + etudes + csp + agglo")), d2)
  data.table(outcome = y, ecart_se_dit_capable = coef(m)[["se_dit_capable"]], lo = confint(m)["se_dit_capable", 1],
             hi = confint(m)["se_dit_capable", 2], p = summary(m)$coefficients["se_dit_capable", 4])
}))
write_tab(oct, "07_self_assessment_test"); print(oct)

# Certainty when right vs when wrong (calibration): share "certain" among correct and incorrect judgments
cal <- L[, .(part_certain = weighted.mean(certain, w), n = .N), by = .(publications = ifelse(faux == 1, "Fausses", "Vraies"),
                                                                       jugement = ifelse(correct == 1, "Correct", "Erroné"))]
mcal <- feols(certain ~ correct | item_f + id, L, weights = ~w, cluster = ~id)
cal_test <- data.table(ecart_certitude_correct_moins_errone = 100 * coef(mcal)[["correct"]], lo = 100 * confint(mcal)[1, 1],
                       hi = 100 * confint(mcal)[1, 2], p = fixest::pvalue(mcal)[["correct"]])
write_tab(cal, "07_certainty_by_correctness"); write_tab(cal_test, "07_certainty_test"); print(cal); print(cal_test)

# Figure 8: self-assessment vs actual acceptance of false and true posts
d8 <- oc[mesure %in% c("acc_faux", "acc_vrai")]
d8[, `:=`(groupe = factor(groupe, levels = levels(r$auto_eval)),
          mesure = factor(mesure, levels = c("acc_faux", "acc_vrai"), labels = c("Publications fausses", "Publications vraies")))]
p8 <- ggplot(d8, aes(estimate, groupe, colour = mesure)) +
  geom_line(aes(group = groupe), colour = CONNECTOR, linewidth = 1) +
  geom_errorbar(aes(xmin = lo, xmax = hi), orientation = "y", width = 0.2, linewidth = 0.4) +
  geom_point(size = 3) +
  scale_colour_manual(values = c("Publications fausses" = FALSE_COL, "Publications vraies" = TRUE_COL), name = NULL) +
  scale_x_continuous(labels = label_percent(), limits = c(0.2, 0.85)) +
  labs(title = "Se dire capable de repérer le faux ne protège pas des publications fausses",
       subtitle = "Part jugeant exactes les publications, selon la réponse à « Pensez-vous être capable de détecter\nles fausses informations ? » (IC à 95 %)",
       x = NULL, y = NULL, caption = SOURCE_CAPTION) + theme_arcom()
save_fig(p8, "fig8_self_assessment", 9, 4.2)
