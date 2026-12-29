# Every target is implemented in make.py so macOS, Linux and Windows share one definition.
# Without Make, run: python make.py <target>
TARGETS = setup generate check-contract lint typecheck test build start dev demo e2e check

.PHONY: $(TARGETS)
$(TARGETS):
	@python3 make.py $@
