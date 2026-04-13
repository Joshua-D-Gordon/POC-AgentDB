-- ============================================
-- Base Schema: Multi-Business Agent Runtime POC
-- ============================================

-- Businesses registered on the platform
CREATE TABLE businesses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('marketing', 'ecommerce', 'crm')),
    created_at TIMESTAMPTZ DEFAULT now()
);

-- ============================================
-- MARKETING (Facebook Ads-style)
-- ============================================

CREATE TABLE marketing_campaigns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID REFERENCES businesses(id) NOT NULL,
    name TEXT NOT NULL,
    objective TEXT,
    total_budget NUMERIC(10,2),
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'active', 'paused', 'completed')),
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE marketing_ad_sets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    campaign_id UUID REFERENCES marketing_campaigns(id) NOT NULL,
    name TEXT NOT NULL,
    targeting JSONB NOT NULL DEFAULT '{}',
    daily_budget NUMERIC(10,2),
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'active', 'paused')),
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE marketing_ads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ad_set_id UUID REFERENCES marketing_ad_sets(id) NOT NULL,
    headline TEXT NOT NULL,
    body TEXT,
    cta TEXT,
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'active', 'paused', 'rejected')),
    created_at TIMESTAMPTZ DEFAULT now()
);

-- ============================================
-- ECOMMERCE (Shopify-style)
-- ============================================

CREATE TABLE ecommerce_products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID REFERENCES businesses(id) NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    price NUMERIC(10,2) NOT NULL,
    inventory INT NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'active', 'archived')),
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE ecommerce_customers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID REFERENCES businesses(id) NOT NULL,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE ecommerce_orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID REFERENCES businesses(id) NOT NULL,
    customer_id UUID REFERENCES ecommerce_customers(id) NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'confirmed', 'shipped', 'delivered', 'cancelled')),
    total NUMERIC(10,2),
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE ecommerce_order_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID REFERENCES ecommerce_orders(id) NOT NULL,
    product_id UUID REFERENCES ecommerce_products(id) NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    unit_price NUMERIC(10,2) NOT NULL
);

-- ============================================
-- CRM (HubSpot-style)
-- ============================================

CREATE TABLE crm_contacts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID REFERENCES businesses(id) NOT NULL,
    name TEXT NOT NULL,
    email TEXT,
    company TEXT,
    stage TEXT NOT NULL DEFAULT 'lead'
        CHECK (stage IN ('lead', 'qualified', 'opportunity', 'customer', 'churned')),
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE crm_deals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID REFERENCES businesses(id) NOT NULL,
    contact_id UUID REFERENCES crm_contacts(id) NOT NULL,
    name TEXT NOT NULL,
    value NUMERIC(10,2),
    stage TEXT NOT NULL DEFAULT 'discovery'
        CHECK (stage IN ('discovery', 'proposal', 'negotiation', 'won', 'lost')),
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE crm_activities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    business_id UUID REFERENCES businesses(id) NOT NULL,
    contact_id UUID REFERENCES crm_contacts(id),
    deal_id UUID REFERENCES crm_deals(id),
    type TEXT NOT NULL CHECK (type IN ('call', 'email', 'meeting', 'note')),
    summary TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- ============================================
-- AUDIT LOG (shared across all business types)
-- ============================================

CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id UUID NOT NULL,
    business_id UUID REFERENCES businesses(id),
    step_number INT NOT NULL,
    thought TEXT,
    action_type TEXT NOT NULL,
    action_payload JSONB,
    guardrail_result TEXT NOT NULL,
    guardrail_details TEXT,
    execution_result JSONB,
    dry_run BOOLEAN DEFAULT false,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX idx_audit_logs_run_id ON audit_logs(run_id);

-- ============================================
-- SEED DATA
-- ============================================

-- Three demo businesses
INSERT INTO businesses (id, name, type) VALUES
    ('b0000000-0000-0000-0000-000000000001', 'SunFit Marketing', 'marketing'),
    ('b0000000-0000-0000-0000-000000000002', 'GreenLeaf Store', 'ecommerce'),
    ('b0000000-0000-0000-0000-000000000003', 'Apex Sales CRM', 'crm');

-- Ecommerce: products
INSERT INTO ecommerce_products (id, business_id, name, description, price, inventory, status) VALUES
    ('a0000001-0000-0000-0000-000000000001', 'b0000000-0000-0000-0000-000000000002', 'Bamboo Water Bottle', 'Eco-friendly 750ml insulated bottle', 29.99, 150, 'active'),
    ('a0000001-0000-0000-0000-000000000002', 'b0000000-0000-0000-0000-000000000002', 'Organic Cotton Tote', 'Reusable shopping bag, natural dye', 14.99, 300, 'active');

-- Ecommerce: customers
INSERT INTO ecommerce_customers (id, business_id, name, email) VALUES
    ('a0000002-0000-0000-0000-000000000001', 'b0000000-0000-0000-0000-000000000002', 'Alice Johnson', 'alice@example.com'),
    ('a0000002-0000-0000-0000-000000000002', 'b0000000-0000-0000-0000-000000000002', 'Bob Smith', 'bob@example.com');

-- CRM: contacts
INSERT INTO crm_contacts (id, business_id, name, email, company, stage) VALUES
    ('a0000003-0000-0000-0000-000000000001', 'b0000000-0000-0000-0000-000000000003', 'Dana Lee', 'dana@acme.com', 'Acme Corp', 'lead'),
    ('a0000003-0000-0000-0000-000000000002', 'b0000000-0000-0000-0000-000000000003', 'Evan Park', 'evan@globex.com', 'Globex Inc', 'qualified');
