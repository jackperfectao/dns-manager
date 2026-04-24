FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    bind9utils \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --no-cache-dir -e ".[dev]" && pip uninstall -y dns-manager 2>/dev/null || true

COPY . .

RUN pip install --no-cache-dir -e .

RUN mkdir -p /data /etc/bind/zones

ENV DB_PATH=/data/dns-manager.db
ENV BIND9_CONFIG_PATH=/etc/bind/named.conf
ENV BIND9_ZONE_DIR=/etc/bind/zones
ENV BIND9_RNDC_PATH=/usr/sbin/rndc
ENV BIND9_RNDC_CONFIG=/etc/bind/rndc.conf
ENV BIND9_NAMED_CHECKCONF=/usr/sbin/named-checkconf
ENV BIND9_NAMED_CHECKZONE=/usr/sbin/named-checkzone

EXPOSE 8080

CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080"]
