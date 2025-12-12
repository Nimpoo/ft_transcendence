#!/bin/bash

# Environment setup for ft_transcendence

cd "$(dirname "$0")"

if [ -f ".env" ]; then
  echo ".env already exists"
  printf "overwrite? (y/N) "; read -n 1 DoIOverwrite; printf "\n"

  if [ "$DoIOverwrite" != "y" ] && [ "$DoIOverwrite" != "Y" ]; then
    exit
  fi

fi

printf "Generating environment variables...\n\n"

# Generate secrets
JWT_SECRET=$(openssl rand -base64 32)
DJANGO_SECRET_KEY=$(openssl rand -base64 32)

# Prompt for deployment settings
printf "\e[0;32mEnter your allowed hosts (comma-separated, e.g., localhost,pong.example.com)\e[0m\n"
printf "ALLOWED_HOSTS [default: localhost]: "; read ALLOWED_HOSTS
ALLOWED_HOSTS=${ALLOWED_HOSTS:-localhost}

printf "\n\e[0;32mEnter your CORS allowed origins (comma-separated, e.g., https://localhost:3000,https://pong.example.com)\e[0m\n"
printf "CORS_ALLOWED_ORIGINS [default: https://localhost:3000]: "; read CORS_ALLOWED_ORIGINS
CORS_ALLOWED_ORIGINS=${CORS_ALLOWED_ORIGINS:-https://localhost:3000}

# PostgreSQL credentials
if [[ -n $USER ]]
then
	PG_USER=$USER
else
	PG_USER=admin
fi

PG_PASSWORD=$(openssl rand -base64 32)

cat << EOF > .env
# Security
JWT_SECRET=$JWT_SECRET
DJANGO_SECRET_KEY=$DJANGO_SECRET_KEY
ALLOWED_HOSTS=$ALLOWED_HOSTS
CORS_ALLOWED_ORIGINS=$CORS_ALLOWED_ORIGINS

# Postgres
POSTGRES_HOST=postgres
POSTGRES_DB=ft_transcendence
POSTGRES_USER=$PG_USER
POSTGRES_PASSWORD=$PG_PASSWORD
EOF

printf "\n\e[0;32m.env file generated successfully!\e[0m\n"
printf "PostgreSQL password for '$PG_USER' is '$PG_PASSWORD'\n"

