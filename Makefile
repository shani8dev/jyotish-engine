PREFIX ?= /usr
LIBDIR = $(DESTDIR)$(PREFIX)/lib/jyotish-engine
# The commands a UI runs (argv in, JSON out); the rest are their modules.
TOOLS = kundali.py kundali_engine.py kundali_forecast.py panchang_times.py astronomy.py

all:

check:
	PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider tests

install:
	install -d $(LIBDIR)
	install -m644 -t $(LIBDIR) jyotish/*.py
	cd jyotish && for t in $(TOOLS); do chmod 755 $(LIBDIR)/$$t; done

.PHONY: all check install
