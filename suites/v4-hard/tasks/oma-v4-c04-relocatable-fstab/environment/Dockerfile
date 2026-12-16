FROM omarchy-sandbox:4.6
USER root
COPY m4 /usr/local/bin/m4
COPY libsigsegv.so.2 /usr/lib/
COPY *-copyright /usr/local/share/licenses/m4/
RUN m4 --version
ENV HOME=/home/omarchy
WORKDIR /home/omarchy/arch-install-scripts
COPY --chown=omarchy:omarchy arch-install-scripts/ ./
RUN chown omarchy:omarchy .
ENTRYPOINT []
CMD ["sleep", "infinity"]
