FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy
WORKDIR /home/omarchy/snap-pac
COPY --chown=omarchy:omarchy snap-pac/ ./
RUN chown omarchy:omarchy .
ENTRYPOINT []
CMD ["sleep", "infinity"]
