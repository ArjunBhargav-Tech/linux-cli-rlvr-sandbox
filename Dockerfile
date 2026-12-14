FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip curl jq procps iproute2 grep sed gawk \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 sysadmin
WORKDIR /srv/app
RUN chown -R sysadmin:sysadmin /srv/app

USER sysadmin
CMD ["sleep", "infinity"]
