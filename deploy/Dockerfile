# Open Terminal image with the od-webui-kit baked in.
#
#   python3 build.py                         # produce dist/terminal
#   docker build -f deploy/Dockerfile -t open-terminal-design .
#
# The kit is copied to /opt/od-webui-kit (read-only, shared). On every start,
# install-kit.sh links it into the home directory so Open Terminal finds the
# skills under ~/.agents/skills and the model finds ~/od. Works with a fresh or
# a persisted home volume, and with Terminals (orchestrator) instances.
ARG BASE_IMAGE=ghcr.io/open-webui/open-terminal:latest
FROM ${BASE_IMAGE}

USER root
COPY dist/terminal/ /opt/od-webui-kit/
COPY deploy/install-kit.sh /usr/local/bin/od-install-kit
COPY deploy/entrypoint-kit.sh /app/entrypoint-kit.sh
RUN chmod 0755 /usr/local/bin/od-install-kit /app/entrypoint-kit.sh \
    && chmod -R a+rX,go-w /opt/od-webui-kit \
    && HOME=/etc/skel /usr/local/bin/od-install-kit /etc/skel
# /etc/skel covers OPEN_TERMINAL_MULTI_USER=true: `useradd -m` copies the links
# into every newly provisioned student home. The entrypoint covers the
# single-user /home/user case (including volumes created before this image).
USER user

ENTRYPOINT ["/usr/bin/tini", "--", "/app/entrypoint-kit.sh"]
CMD ["run"]
