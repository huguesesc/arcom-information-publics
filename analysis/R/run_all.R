# Run the whole analysis in order. From the repository root:  Rscript analysis/R/run_all.R
scripts <- c("01_prepare.R", "02_descriptives.R", "03_variance_decomposition.R", "04_regressions.R",
             "05_experiment.R", "06_robustness.R", "07_other_angles.R", "08_appendix.R", "09_check_findings.R")
for (s in scripts) {
  cat("\n==========", s, "==========\n")
  t0 <- Sys.time()
  status <- system2("Rscript", file.path("analysis/R", s))
  if (status != 0) stop("Échec : ", s)
  cat("  (", round(as.numeric(difftime(Sys.time(), t0, units = "secs"))), "s )\n")
}
