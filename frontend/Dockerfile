FROM nginx:alpine

# Remove default nginx config and content
RUN rm -rf /usr/share/nginx/html/* /etc/nginx/conf.d/*

# Copy built Angular app (you already have dist/saarathiaiapp/browser)
COPY dist/saarathiaiapp/ /usr/share/nginx/html/saarathiaiapp/
# Copy our custom nginx config
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80
