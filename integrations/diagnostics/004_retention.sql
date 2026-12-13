-- HUB07: allow the diagnostics worker to honor the 90-day retention period.
GRANT DELETE ON upex_diagnostics.submissions TO upex_diagnostics_writer;
