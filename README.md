# billing-ui-infra

Application infrastructure repo for the **Billing UI**, consuming the shared
`tf-mod-networking` Terraform module via git source refs.

## Prerequisites

| Tool | Version |
|------|---------|
| Terraform | >= 1.0.0 |
| Python | >= 3.8 |
| GNU Make | any |

## Repository layout

```
billing-ui-infra/
├── Makefile
├── azure-pipelines.yml
├── tools/
│   └── validate_module_sources.py
└── envs/
    ├── dev/
    │   ├── main.tf
    │   ├── versions.tf
    │   └── module-lock.json
    └── prod/
        ├── main.tf
        ├── versions.tf
        └── module-lock.json
```

## Environments

| Environment | Address Space | Subnet Count | Module Ref |
|-------------|--------------|--------------|------------|
| dev | 10.30.0.0/16 | 3 | v1.0.0 |
| prod | 10.40.0.0/16 | 3 | v1.0.0 |

## How this repo differs from payments-api-infra

Where `payments-api-infra` directly outputs `module.networking.subnet_ids`,
this repo **derives locals** from the module output:

- `primary_subnet_id` — selects the first subnet from the list.
- `subnet_ids_csv` — joins all subnet IDs into a comma-separated string.
- `ui_subnet_ids` — passes the full list through an output with a
  UI-specific name.

This means a breaking change in the networking module (e.g. the v2 rename of
`subnet_ids` → `private_subnet_ids`) will surface in *different* Terraform
expressions compared to `payments-api-infra`.

## Running validation

```bash
# Format check + terraform validate for all envs
make validate

# Format only
make fmt
```

The `make validate` target will:
1. Run `tools/validate_module_sources.py` to check module names, source refs,
   and lock-file consistency.
2. Run `terraform fmt -check` on each environment.
3. Run `terraform init -backend=false` and `terraform validate` on each
   environment.

## Simulating a module upgrade (v1 → v2)

### 1. Bump the ref automatically

```bash
make upgrade-networking-v2
```

This updates the module source ref from `v1.0.0` to `v2.0.0` in both
`envs/*/main.tf` and `envs/*/module-lock.json`.

### 2. Observe the breaking change

```bash
make validate
```

`terraform validate` will **fail** because v2 of the networking module renamed
the output `subnet_ids` → `private_subnet_ids`. In this repo the failure
appears inside the `locals` block where `module.networking.subnet_ids` is
referenced to derive `primary_subnet_id` and `subnet_ids_csv`.

### 3. Fix the breaking change

In each environment's `main.tf`, update the references:

```hcl
# Before (v1)
locals {
  primary_subnet_id = module.networking.subnet_ids[0]
  subnet_ids_csv    = join(",", module.networking.subnet_ids)
}

# After (v2)
locals {
  primary_subnet_id = module.networking.private_subnet_ids[0]
  subnet_ids_csv    = join(",", module.networking.private_subnet_ids)
}
```

Then re-run `make validate` — it should pass.
