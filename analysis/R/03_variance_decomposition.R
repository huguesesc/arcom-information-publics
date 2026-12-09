# How much of "believing a false post" comes from the statement vs from the person?
source("analysis/R/00_setup.R")
suppressPackageStartupMessages(library(lme4))
P <- readRDS(file.path(CACHE, "prepared.rds")); L <- P$L
F <- L[faux == 1 & !is.na(sexe)]   # 7 false statements; 2 non-binary respondents dropped (no sex category)

GROUPS <- list(
  "Affirmation (laquelle des 7)" = "item_f",
  "Profil socio-démographique" = c("age", "sexe", "etudes", "csp", "agglo"),
  "Habitudes d'information" = c("source_pref", "rs_daily", "tv_daily", "exposition", "verification"),
  "Attitudes (confiance, politique, complot)" = c("confiance_info", "position", "complot", "confiance_inst"))
r2_of <- function(vars, data, y = "accept", wt = TRUE) {
  if (!length(vars)) return(0)
  f <- as.formula(paste(y, "~", paste(vars, collapse = " + ")))
  m <- if (wt) lm(f, data = data, weights = w) else lm(f, data = data)
  summary(m)$r.squared
}
shapley <- function(data, y = "accept", wt = TRUE) {
  g <- names(GROUPS); k <- length(g)
  subsets <- unlist(lapply(0:k, function(s) combn(g, s, simplify = FALSE)), recursive = FALSE)
  val <- sapply(subsets, function(s) r2_of(unlist(GROUPS[s]), data, y, wt))
  key <- function(s) paste0("k:", paste(g[g %in% s], collapse = "|"))
  names(val) <- sapply(subsets, key)
  sh <- sapply(g, function(j) {
    tot <- 0
    for (s in subsets) if (!(j %in% s)) {
      wgt <- factorial(length(s)) * factorial(k - length(s) - 1) / factorial(k)
      tot <- tot + wgt * (val[[key(c(s, j))]] - val[[key(s)]])
    }
    tot })
  data.table(groupe = g, shapley_r2 = as.numeric(sh), r2_seul = sapply(g, function(j) r2_of(GROUPS[[j]], data, y, wt)),
             r2_total = val[[key(g)]])
}
sh_main <- shapley(F)[, version := "Principal (pondéré, « exacte » ou « plutôt exacte »)"]
sh_strict <- shapley(F, "accept_strict")[, version := "Définition stricte (« exacte » seulement)"]
sh_unw <- shapley(F, wt = FALSE)[, version := "Non pondéré"]
SH <- rbind(sh_main, sh_strict, sh_unw)
SH[, part_du_total := shapley_r2 / r2_total]
write_tab(SH, "03_shapley_r2")
print(SH)

# Upper bound for "everything about the person": respondent fixed effects (includes noise with 7 items each)
r2_fe <- function(f) fitstat(feols(f, data = F, weights = ~w), "r2")[[1]]
FE <- data.table(modele = c("Affirmation seule (effets fixes)", "Personne seule (effets fixes répondant)", "Affirmation + personne"),
                 r2 = c(r2_fe(accept ~ 1 | item), r2_fe(accept ~ 1 | id), r2_fe(accept ~ 1 | item + id)))
write_tab(FE, "03_fixed_effect_r2")
print(FE)

# Mixed models with crossed random effects (unweighted; variance components)
m0 <- lmer(accept ~ 1 + (1 | id) + (1 | item), data = F)
covars <- paste(unlist(GROUPS[-1]), collapse = " + ")
m1 <- lmer(as.formula(paste("accept ~", covars, "+ (1 | id) + (1 | item)")), data = F)
g0 <- glmer(accept ~ 1 + (1 | id) + (1 | item), data = F, family = binomial, nAGQ = 0)
g1 <- glmer(as.formula(paste("accept ~", covars, "+ (1 | id) + (1 | item)")), data = F, family = binomial, nAGQ = 0)
vc <- function(m, scale_resid = NULL) {
  v <- as.data.table(VarCorr(m))[, .(grp, vcov)]
  if (!is.null(scale_resid)) v <- rbind(v, data.table(grp = "Residual", vcov = scale_resid))
  v[, share := vcov / sum(vcov)]; v }
MM <- rbind(
  vc(m0)[, modele := "Linéaire, sans covariables"], vc(m1)[, modele := "Linéaire, avec covariables"],
  vc(g0, pi^2 / 3)[, modele := "Logit, sans covariables"], vc(g1, pi^2 / 3)[, modele := "Logit, avec covariables"])
MM[, grp := fifelse(grp == "id", "Personne (répondant)", fifelse(grp == "item", "Affirmation", "Résiduel (réponse ponctuelle)"))]
write_tab(MM, "03_mixed_variance_components")
print(MM)
red <- 1 - MM[modele == "Logit, avec covariables" & grp == "Personne (répondant)", vcov] /
           MM[modele == "Logit, sans covariables" & grp == "Personne (répondant)", vcov]
cat("Share of person-level variance explained by covariates (logit):", round(red, 3), "\n")
fwrite(data.table(part_variance_personne_expliquee_par_covariables = red), file.path(TAB, "03_person_variance_explained.csv"))

# Figure 3: Shapley decomposition (main version)
d <- sh_main[, .(groupe = factor(groupe, levels = rev(names(GROUPS))), v = shapley_r2)]
p3 <- ggplot(d, aes(v, groupe)) + geom_col(fill = NEUTRAL, width = 0.6) +
  geom_text(aes(label = paste0(formatC(100 * v, format = "f", digits = 1), " pts")), hjust = -0.15, size = 3.4, colour = TEXT) +
  scale_x_continuous(labels = function(x) paste0(100 * x, " pts"), expand = expansion(mult = c(0, 0.25))) +
  labs(title = "Ce qui explique le plus l'acceptation d'une publication fausse : l'affirmation elle-même",
       subtitle = paste0("Part de la variance expliquée (R², décomposition de Shapley) · total = ",
                         formatC(100 * sh_main$r2_total[1], format = "f", digits = 1), " pts sur 100"),
       x = NULL, y = NULL, caption = paste(SOURCE_CAPTION, "\n7 publications fausses × 1 999 répondants, régression linéaire pondérée.")) + theme_arcom()
save_fig(p3, "fig3_variance_decomposition", 9, 4)
