FROM nousresearch/hermes-agent:latest
USER root
RUN /opt/hermes/tools/uv-0.13.5-linux-x64/uv pip install --python /opt/hermes/.venv/bin/python pytest
COPY plugin /plugin
COPY run_test.sh e2e.py /test/
RUN cd /plugin && git init -q && git -c user.name=t -c user.email=t@t add -A && git -c user.name=t -c user.email=t@t commit -qm v0.1.0 && chown -R hermes:hermes /plugin /test
ENTRYPOINT ["bash", "/test/run_test.sh"]
