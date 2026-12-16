FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy PYTHONDONTWRITEBYTECODE=1
ENTRYPOINT []
CMD ["sleep", "infinity"]
WORKDIR /home/omarchy
COPY --chown=omarchy:omarchy plugin/ market-plugin/
COPY --chown=omarchy:omarchy session/ .local/state/market-plugin/
