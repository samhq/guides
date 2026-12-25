# syntax=docker/dockerfile:1
#
# The Health Data Guides workbench: every tool that every guide's examples, labs and exercises
# use, in one image. Built for Intel (amd64) and ARM (arm64). See workbench/README.md.
#
# Build from the top of the repository:  docker build -f workbench/Dockerfile -t guides-workbench .

FROM node:22.24.0-bookworm-slim AS node

FROM eclipse-temurin:21-jdk-noble

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8

# System tools, Python, Ruby (for Jekyll) and socat (see bin/workbench-entrypoint).
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl git jq less nano unzip socat \
      python3 python3-venv \
      ruby \
 && rm -rf /var/lib/apt/lists/*

# Node.js 22, from the official image.
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
 && npm install -g fsh-sushi@3.21.1 \
 && npm cache clean --force

# Jekyll, which the IG Publisher calls to build an IG's website. The compilers it needs to
# install are removed again afterwards.
RUN apt-get update \
 && apt-get install -y --no-install-recommends ruby-dev build-essential zlib1g-dev \
 && gem install jekyll -v 4.4.1 --no-document \
 && apt-get purge -y ruby-dev build-essential zlib1g-dev \
 && apt-get autoremove -y --purge \
 && rm -rf /var/lib/apt/lists/*

# Python packages, in a virtual environment that is first on the PATH.
COPY workbench/requirements.txt /tmp/requirements.txt
RUN python3 -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt \
 && rm /tmp/requirements.txt
ENV PATH=/opt/venv/bin:$PATH

# The CQL engine packages that examples/cql uses (and the DHIS2, SMART and terminology
# capstones through it). Installed at /node_modules, where Node finds them from any folder.
COPY examples/cql/package.json examples/cql/package-lock.json /tmp/cql/
RUN cd /tmp/cql && npm ci --omit=dev --no-audit --no-fund \
 && mv node_modules /node_modules \
 && cd / && rm -rf /tmp/cql && npm cache clean --force

# Java tools, pinned and checked.
ARG VALIDATOR_VERSION=7.0.10
ARG VALIDATOR_SHA256=ffbde7e60e6a949a0bc6f73461732f06f47fad96e2df13bd95094c83e5143e37
ARG PUBLISHER_VERSION=3.0.11
ARG PUBLISHER_SHA256=7aa946c1f0d8c6fd46d7c3ce6b3fdde467f75030334c9191c11d5c4217b1131b
ARG SYNTHEA_VERSION=v4.0.0
ARG SYNTHEA_SHA256=ed43c20ad40ba5c3bc724503a5af032715fe3c491620b766148e7c2361e6ecc1
RUN mkdir -p /opt/tools \
 && curl -sSfL --retry 5 --retry-delay 15 --retry-all-errors -o /opt/tools/validator_cli.jar \
      "https://github.com/hapifhir/org.hl7.fhir.core/releases/download/${VALIDATOR_VERSION}/validator_cli.jar" \
 && curl -sSfL --retry 5 --retry-delay 15 --retry-all-errors -o /opt/tools/publisher.jar \
      "https://github.com/HL7/fhir-ig-publisher/releases/download/${PUBLISHER_VERSION}/publisher.jar" \
 && curl -sSfL --retry 5 --retry-delay 15 --retry-all-errors -o /opt/tools/synthea.jar \
      "https://github.com/synthetichealth/synthea/releases/download/${SYNTHEA_VERSION}/synthea-with-dependencies.jar" \
 && printf '%s  %s\n' "$VALIDATOR_SHA256" /opt/tools/validator_cli.jar \
      "$PUBLISHER_SHA256" /opt/tools/publisher.jar \
      "$SYNTHEA_SHA256" /opt/tools/synthea.jar | sha256sum -c -
ENV FHIR_VALIDATOR_JAR=/opt/tools/validator_cli.jar \
    IG_PUBLISHER_JAR=/opt/tools/publisher.jar \
    SYNTHEA_JAR=/opt/tools/synthea.jar

# Maven (from Maven Central, checked against its published SHA-512), with the libraries and
# plugins that the FHIR guide's Lab C needs, so it builds offline.
ARG MAVEN_VERSION=3.9.11
RUN base="https://repo.maven.apache.org/maven2/org/apache/maven/apache-maven/${MAVEN_VERSION}" \
 && curl -sSfL --retry 5 --retry-delay 15 --retry-all-errors -o /tmp/maven.tar.gz "$base/apache-maven-${MAVEN_VERSION}-bin.tar.gz" \
 && echo "$(curl -sSfL --retry 5 --retry-delay 15 --retry-all-errors "$base/apache-maven-${MAVEN_VERSION}-bin.tar.gz.sha512")  /tmp/maven.tar.gz" | sha512sum -c - \
 && tar -xzf /tmp/maven.tar.gz -C /opt \
 && mv "/opt/apache-maven-${MAVEN_VERSION}" /opt/maven \
 && ln -s /opt/maven/bin/mvn /usr/local/bin/mvn \
 && rm /tmp/maven.tar.gz
COPY examples/fhir/labs/java/ /tmp/labc/
RUN mkdir -p /opt/m2 \
 && printf '<settings><localRepository>/opt/m2</localRepository></settings>\n' > /opt/maven/conf/settings.xml \
 && cd /tmp/labc \
 && mvn -B -q org.apache.maven.plugins:maven-dependency-plugin:3.8.1:go-offline compile \
 && mvn -B -q org.apache.maven.plugins:maven-dependency-plugin:3.8.1:copy-dependencies \
      -DincludeScope=runtime -DoutputDirectory=/tmp/labc-deps \
 && mvn -B -q org.codehaus.mojo:exec-maven-plugin:3.5.0:help \
 && rm -rf /tmp/labc-deps \
 && cd / && rm -rf /tmp/labc \
 && chmod -R a+rwX /opt/m2

# A user to work as. The Ubuntu base image's own user (uid 1000) is replaced by "learner".
# HOME is writable by any uid, for hosts whose user id is not 1000.
RUN userdel -r ubuntu 2>/dev/null; \
    useradd -m -u 1000 -s /bin/bash learner \
 && chmod 1777 /home/learner
ENV HOME=/home/learner

COPY workbench/bin/ /usr/local/bin/

WORKDIR /workspace
USER learner
ENTRYPOINT ["/usr/local/bin/workbench-entrypoint"]
CMD ["sleep", "infinity"]
