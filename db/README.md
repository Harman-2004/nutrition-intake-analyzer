# Database Schema & Initial Setup

This directory contains database initialization scripts and configuration templates for PostgreSQL.

## Contents
- `init.sql`: Main raw SQL script to construct tables and constraints for the Smart Nutrition Analyzer.
- `README.md`: This file.

## Migrations
For local and production deployments, SQLAlchemy and Alembic are used to manage database migrations. 

The `init.sql` serves as a baseline schema setup for local Docker quick-starts.
