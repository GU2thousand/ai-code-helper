# Inventory

The fixture is a local Python CLI. Use a fixture-specific `--store`. A removal of an unknown ID must exit 2 with an error and leave the store untouched. Downstream jobs treat exit 0 as confirmation that an inventory record was removed.
