# Provenance

The strategy logic, indicators, risk engine, and confluence gate in this
repository are the original work of the authors. Broker integration is
left as an abstract interface; this repository contains no broker-specific
client code, no proprietary venue API implementation, and no reference
material scraped from any third party.

Implementers are responsible for selecting a broker SDK whose terms permit
redistribution and derivative works (e.g. Interactive Brokers via
`ib_insync`). See `src/propfirmbot/broker/README.md` for guidance on
license-clean adapter targets.
