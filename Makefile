ENVS := envs/dev envs/prod

.PHONY: fmt validate upgrade-networking-v2

fmt:
	@for env in $(ENVS); do \
		echo "--- terraform fmt $$env ---"; \
		terraform fmt $$env; \
	done

validate:
	@echo "=== Module-source / lock-file validation ==="
	python3 tools/validate_module_sources.py
	@for env in $(ENVS); do \
		echo "=== $$env: fmt -check ==="; \
		terraform fmt -check $$env || exit 1; \
		echo "=== $$env: init ==="; \
		terraform -chdir=$$env init -backend=false || exit 1; \
		echo "=== $$env: validate ==="; \
		terraform -chdir=$$env validate || exit 1; \
	done
	@echo "ALL VALIDATIONS PASSED"

upgrade-networking-v2:
	@echo "Bumping networking module ref from v1.0.0 to v2.0.0 ..."
	@for env in $(ENVS); do \
		sed -i.bak 's|versions/v1|versions/v2|g' $$env/main.tf && rm -f $$env/main.tf.bak; \
		sed -i.bak 's|"ref": "v1.0.0"|"ref": "v2.0.0"|g' $$env/module-lock.json && rm -f $$env/module-lock.json.bak; \
		sed -i.bak 's|versions/v1|versions/v2|g' $$env/module-lock.json && rm -f $$env/module-lock.json.bak; \
	done
	@echo "Done. Run 'make validate' to see the breaking change."
