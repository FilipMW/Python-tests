FROM jenkins/jenkins:lts-jdk21

USER root

# Docker CLI + Compose plugin: the pipeline starts the apps under test through the host's Docker.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl gnupg libatomic1 \
 && install -m 0755 -d /etc/apt/keyrings \
 && curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc \
 && echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
      > /etc/apt/sources.list.d/docker.list \
 && apt-get update \
 && apt-get install -y --no-install-recommends docker-ce-cli docker-compose-plugin \
 && rm -rf /var/lib/apt/lists/*

# uv: installs Python and the project's dependencies during the build.
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /uvx /usr/local/bin/

# System libraries Chromium needs (libatomic1 above is for the Node runtime Playwright bundles). The browser itself is downloaded by the pipeline and cached.
# Keep the version in step with playwright in uv.lock.
RUN uvx --python 3.13 --from playwright==1.65.3 playwright install-deps chromium \
 && rm -rf /var/lib/apt/lists/*

# The repo is mounted from Windows with a different owner; let git use it.
RUN git config --system --add safe.directory '*'

COPY plugins.txt /usr/share/jenkins/ref/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/ref/plugins.txt

COPY casc.yaml /var/jenkins_config/casc.yaml
ENV CASC_JENKINS_CONFIG=/var/jenkins_config/casc.yaml
