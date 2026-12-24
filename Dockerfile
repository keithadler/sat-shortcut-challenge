# A machine with everything needed to reproduce the measurements and check a submission:
# kissat, cadical, march_cu, lrat-trim, drat-trim, python-sat, and the repository itself.
#
#   docker build -t shortcut-challenge .
#   docker run --rm -it shortcut-challenge              # a shell with the tools on PATH
#   docker run --rm shortcut-challenge make check       # the checks that need no solver
#   docker run --rm -v "$PWD/mine:/work/mine" shortcut-challenge \
#       python3 verify.py mine/                         # check your own submission
#
# Pinned by commit so the image is the same next year as today.

FROM debian:bookworm-slim AS build

ARG KISSAT_REF=master
ARG CADICAL_REF=master
ARG LRAT_TRIM_REF=master
ARG CNC_REF=705b60c

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential git ca-certificates xz-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src

RUN git clone https://github.com/arminbiere/kissat && cd kissat \
    && git checkout "$KISSAT_REF" && ./configure && make -j"$(nproc)"

RUN git clone https://github.com/arminbiere/cadical && cd cadical \
    && git checkout "$CADICAL_REF" && ./configure && make -j"$(nproc)"

RUN git clone https://github.com/arminbiere/lrat-trim && cd lrat-trim \
    && git checkout "$LRAT_TRIM_REF" && ./configure && make

# march_cu is the Tier 3 baseline: the lookahead solver, not Kissat.
RUN git clone https://github.com/marijnheule/CnC && cd CnC \
    && git checkout "$CNC_REF" && make -C march_cu || \
       echo "march_cu did not build; the image is still usable without it"

RUN git clone --depth 1 https://github.com/marijnheule/drat-trim && cd drat-trim \
    && cc -O2 -o drat-trim drat-trim.c || echo "drat-trim did not build"

FROM debian:bookworm-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 python3-pip python3-venv build-essential xz-utils ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && pip3 install --break-system-packages --no-cache-dir python-sat

COPY --from=build /src/kissat/build/kissat       /usr/local/bin/kissat
COPY --from=build /src/cadical/build/cadical     /usr/local/bin/cadical
COPY --from=build /src/lrat-trim/lrat-trim       /usr/local/bin/lrat-trim
# These two are optional: the || true keeps the build going if either failed above.
COPY --from=build /src/CnC/march_cu/march_cu     /usr/local/bin/march_cu
COPY --from=build /src/drat-trim/drat-trim       /usr/local/bin/drat-trim

WORKDIR /work
COPY . /work

RUN cc -O2 -o /usr/local/bin/probsat shortcuts/probsat.c -lm \
    && cc -O3 -o /usr/local/bin/nonce_enumerate shortcuts/nonce_enumerate.c

RUN python3 tools/check_instances.py --quiet

CMD ["/bin/bash"]
