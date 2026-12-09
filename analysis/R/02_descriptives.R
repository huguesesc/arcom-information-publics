# Weighted descriptives with design-based 95% CIs (weights only: quota online panel, no strata/PSU published).
source("analysis/R/00_setup.R")
P <- readRDS(file.path(CACHE, "prepared.rds")); r <- P$r; L <- P$L; ITEMS <- P$ITEMS
des <- svydesign(ids = ~1, weights = ~w, data = r)

# 1. Statement-level acceptance (respondent-weighted share accepting each statement)
items <- rbindlist(lapply(1:10, function(i) {
  d <- svydesign(ids = ~1, weights = ~w, data = L[item == i])
  m <- svymean(~accept, d); ci <- confint(m)
  data.table(item = i, accept = coef(m)[[1]], lo = ci[1], hi = ci[2],
             strict = coef(svymean(~accept_strict, d))[[1]], deja_vu = coef(svymean(~deja_vu, d))[[1]],
             certain = coef(svymean(~certain, d))[[1]])
}))
items <- merge(ITEMS, items, by = "item")
write_tab(items, "02_acceptance_by_statement")

# 2. Group profiles: false acceptance, true acceptance, discernment
vars <- c(age = "Âge", sexe = "Sexe", etudes = "Niveau d'études", csp = "Catégorie sociale", agglo = "Taille d'agglomération",
          source_pref = "Source d'info préférée", exposition = "Exposition déclarée aux fausses infos",
          verification = "Vérifie avant de partager", confiance_info = "Confiance dans l'information",
          position = "Positionnement politique", complot = "Théories du complot approuvées")
grp <- rbindlist(lapply(names(vars), function(v) {
  f <- as.formula(paste0("~", v))
  rbindlist(lapply(c("acc_faux", "acc_vrai", "discernement"), function(y) {
    s <- svyby(as.formula(paste0("~", y)), f, des, svymean, na.rm = TRUE, vartype = "ci")
    data.table(variable = vars[[v]], groupe = as.character(s[[v]]), mesure = y,
               estimate = s[[y]], lo = s$ci_l, hi = s$ci_u)
  }))
}))
nn <- rbindlist(lapply(names(vars), function(v) r[!is.na(get(v)), .(variable = vars[[v]], n = .N), by = .(groupe = as.character(get(v)))]))
grp <- merge(grp, nn, by = c("variable", "groupe"))
grp[n < 50, c("estimate", "lo", "hi") := list(NA_real_, NA_real_, NA_real_)]   # dashboard rule: mask n < 50
write_tab(grp, "02_profiles_by_group")

# Headline self-reports (match dashboard): weekly exposure, always verifies
head <- data.table(
  indicateur = c("Exposé au moins chaque semaine", "Vérifie systématiquement avant de partager", "A déjà partagé une info fausse",
                 "Accepte en moyenne (faux)", "Accepte en moyenne (vrai)", "Discernement moyen (vrai - faux)"),
  var = c("expo_hebdo", "verif_toujours", "a_partage_faux", "acc_faux", "acc_vrai", "discernement"))
head[, c("estimate", "lo", "hi") := rbindlist(lapply(var, function(v) {
  m <- svymean(as.formula(paste0("~", v)), des); ci <- confint(m); list(coef(m)[[1]], ci[1], ci[2]) }))]
write_tab(head, "02_headline")
print(head)

# Figure 1: statements ranked by acceptance
items[, lab := factor(short, levels = short[order(status, accept)])]
p1 <- ggplot(items, aes(accept, lab, colour = status)) +
  geom_segment(aes(x = 0, xend = accept, yend = lab), colour = CONNECTOR, linewidth = 0.6) +
  geom_errorbar(aes(xmin = lo, xmax = hi), orientation = "y", width = 0.25, colour = TEXT, linewidth = 0.4) +
  geom_point(size = 3.2) +
  geom_text(aes(label = paste0(pct(accept), " %")), nudge_y = 0.33, size = 3.2, colour = TEXT) +
  scale_colour_manual(values = c(Fausse = FALSE_COL, Vraie = TRUE_COL), name = NULL,
                      labels = c(Fausse = "Publication fausse", Vraie = "Publication vraie")) +
  scale_x_continuous(labels = label_percent(), limits = c(0, 1), expand = c(0, 0.01)) +
  labs(title = "La croyance dépend d'abord de l'affirmation",
       subtitle = "Part des répondants jugeant la publication « exacte » ou « plutôt exacte » (IC à 95 %)",
       x = NULL, y = NULL, caption = SOURCE_CAPTION) + theme_arcom()
save_fig(p1, "fig1_acceptance_by_statement", 8.5, 5.2)

# Figure 2: false vs true acceptance by age (both measures together)
ga <- grp[variable == "Âge" & mesure %in% c("acc_faux", "acc_vrai")]
ga[, groupe := factor(groupe, levels = rev(levels(r$age)))]
ga[, mesure := factor(mesure, levels = c("acc_faux", "acc_vrai"), labels = c("Publications fausses", "Publications vraies"))]
p2 <- ggplot(ga, aes(estimate, groupe, colour = mesure, shape = mesure)) +
  geom_line(aes(group = groupe), colour = CONNECTOR, linewidth = 1) +
  geom_errorbar(aes(xmin = lo, xmax = hi), orientation = "y", width = 0.2, linewidth = 0.4) +
  geom_point(size = 3.2) +
  scale_colour_manual(values = c("Publications fausses" = FALSE_COL, "Publications vraies" = TRUE_COL), name = NULL) +
  scale_shape_manual(values = c("Publications fausses" = 16, "Publications vraies" = 18), name = NULL) +
  scale_x_continuous(labels = label_percent(), limits = c(0.25, 0.85)) +
  labs(title = "Acceptation des publications fausses et vraies selon l'âge",
       subtitle = "Moyenne des 7 publications fausses et des 3 vraies (IC à 95 %)",
       x = NULL, y = NULL, caption = SOURCE_CAPTION) + theme_arcom()
save_fig(p2, "fig2_acceptance_by_age", 8, 4.2)
