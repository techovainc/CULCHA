# Static hosting for the CULCHA site clone (works out of the box on Coolify).
FROM nginx:1.27-alpine

# Drop the default site and use our config.
RUN rm -f /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/conf.d/site.conf

# The cloned website.
COPY site/ /usr/share/nginx/html/

EXPOSE 80

# Coolify reads this to decide whether the container is healthy.
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD wget -q --spider http://127.0.0.1/healthz || exit 1
