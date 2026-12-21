# Source adapters

No source adapters are implemented yet.

Each adapter should:
1. read a pinned source revision;
2. preserve the raw record and source-native identifier;
3. map only fields supported by source evidence;
4. retain source labels without semantic rewriting;
5. emit a UIIB record plus a machine-readable mapping report;
6. report unmapped fields and lossiness;
7. include fixtures and tests proving source-record immutability.
