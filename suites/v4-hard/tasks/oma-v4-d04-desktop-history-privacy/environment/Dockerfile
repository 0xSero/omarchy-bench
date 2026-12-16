FROM omarchy-sandbox:4.6
USER root
COPY bun.gz /tmp/
COPY bun.LICENSE /usr/local/share/licenses/bun/LICENSE
RUN gzip -dc /tmp/bun.gz > /usr/local/bin/bun && chmod 755 /usr/local/bin/bun && rm /tmp/bun.gz && bun --version
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
WORKDIR /home/omarchy/project
RUN chown omarchy:omarchy .
COPY --chown=omarchy:omarchy repo/ ./
ENTRYPOINT []
CMD ["sleep", "infinity"]
