FROM omarchy-sandbox:4.6
USER root
COPY bats/ /opt/bats/
ENV BATS_LIB_PATH=/opt/bats
ENV HOME=/home/omarchy
WORKDIR /home/omarchy/mkinitcpio
COPY --chown=omarchy:omarchy mkinitcpio/ ./
RUN chown omarchy:omarchy .
ENTRYPOINT []
CMD ["sleep", "infinity"]
