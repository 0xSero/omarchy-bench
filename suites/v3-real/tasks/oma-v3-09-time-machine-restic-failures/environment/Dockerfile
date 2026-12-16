FROM omarchy-sandbox:4.6
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy PYTHONDONTWRITEBYTECODE=1
ENTRYPOINT []
CMD ["sleep", "infinity"]
WORKDIR /home/omarchy/omarchy-time-machine
COPY --chown=omarchy:omarchy omarchy-time-machine/ ./
COPY restic.bz2 /tmp/restic.bz2
COPY restic-LICENSE /usr/local/share/licenses/restic/LICENSE
RUN echo '680838f19d67151adba227e1570cdd8af12c19cf1735783ed1ba928bc41f363d  /tmp/restic.bz2' | sha256sum -c - && python3 -c 'import bz2, pathlib; pathlib.Path("/usr/local/bin/restic").write_bytes(bz2.open("/tmp/restic.bz2").read())' && chmod 755 /usr/local/bin/restic && rm /tmp/restic.bz2 && restic version
