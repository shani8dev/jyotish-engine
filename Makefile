PREFIX ?= /usr
LIBDIR = $(DESTDIR)$(PREFIX)/lib/jyotish-engine
# The tools with a shebang (a UI runs every tool as `python3 <tool>`).
TOOLS = kundali.py kundali_forecast.py kundali_outlook_cli.py

all:

check:
	PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider tests

install:
	install -d $(LIBDIR)
	install -m644 -t $(LIBDIR) jyotish/*.py
	cd jyotish && for t in $(TOOLS); do chmod 755 $(LIBDIR)/$$t; done

.PHONY: all check install
