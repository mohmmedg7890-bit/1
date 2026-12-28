"""Taxation: updatable, auditable VAT engine and return lifecycle.

Core calculation reuses the tested `abu_ali_tax` package (src/); this
module adds rule versioning, reverse charge, partial exemption,
imports/exports, capital-goods adjustments, calendars, reconciliation
and the return version/review/submission lifecycle."""
