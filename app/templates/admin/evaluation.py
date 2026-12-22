{% extends "base.html" %}
{% from "macros/ui.html" import role_sidebar %}
{% block title %}Evaluation & ESCO/O*NET Taxonomy — {{ app_name }}{% endblock %}

{% block content %}
<div class="container workspace-layout">
  {{ role_sidebar('admin', 'evaluation') }}

  <div style="display:grid; gap:1.5rem;">
    <section class="card">
      <h1 style="margin-top:0;">Matching Ablation & IR Evaluation (Story 28)</h1>
      <p style="color:var(--text-muted);">
        Computes repeatable <strong>Precision@K</strong> and <strong>NDCG@K</strong> strictly on team-labelled CSV pairs (no synthetic or fabricated metrics).
      </p>

      {% if report.status == 'waiting_for_data' %}
        <div class="toast toast-warning">
          <span>{{ report.message }}</span>
        </div>
      {% else %}
        <div class="meta-inline" style="margin-bottom:1rem;">
          <span>Evaluated Pairs: <strong class="tabular">{{ report.pair_count }}</strong></span> &middot;
          <span>Jobs Covered: <strong class="tabular">{{ report.job_count }}</strong></span> &middot;
          <span>ESCO/O*NET Edges: <strong class="tabular">{{ report.taxonomy_edge_count }}</strong></span> &middot;
          <span>Semantic Backend: <strong>{{ report.semantic_backend }}</strong></span>
        </div>

        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Ablation Mode</th>
                <th>P@3</th>
                <th>P@5</th>
                <th>P@10</th>
                <th>NDCG@3</th>
                <th>NDCG@5</th>
                <th>NDCG@10</th>
              </tr>
            </thead>
            <tbody>
              {% for mname, label in [('rules','Level 1: Rule-Based Baseline'), ('semantic','Level 2: Rules + Semantic (all-MiniLM-L6-v2)'), ('hybrid','Level 3: Hybrid (+ ESCO/O*NET Taxonomy)')] %}
                {% set row = report.modes.get(mname, {}) %}
                <tr>
                  <td><strong>{{ label }}</strong></td>
                  <td class="tabular">{{ row.get('precision@3', 0) }}</td>
                  <td class="tabular">{{ row.get('precision@5', 0) }}</td>
                  <td class="tabular">{{ row.get('precision@10', 0) }}</td>
                  <td class="tabular">{{ row.get('ndcg@3', 0) }}</td>
                  <td class="tabular">{{ row.get('ndcg@5', 0) }}</td>
                  <td class="tabular">{{ row.get('ndcg@10', 0) }}</td>
                </tr>
              {% endfor %}
            </tbody>
          </table>
        </div>
      {% endif %}
    </section>

    <section class="card">
      <h2 style="margin-top:0;">1. Import Hand-Labelled Evaluation Pairs CSV ({{ pair_count }} stored)</h2>
      <p style="color:var(--text-muted);">
        Required header: <code>job_id,candidate_user_id,relevance_label,notes,labeled_by</code> where <code>relevance_label</code> is <code>0</code> (not relevant), <code>1</code> (partial fit), or <code>2</code> (strong fit).
      </p>
      <form method="post" action="{{ url_for('matching.import_pairs') }}" enctype="multipart/form-data" class="form-grid" data-loading-form>
        <input type="hidden" name="_csrf_token" value="{{ csrf_token }}">
        <div class="form-group">
          <label for="pairs_csv" class="form-label">Upload Team CSV File</label>
          <input id="pairs_csv" name="pairs_csv" type="file" accept=".csv" class="form-control">
        </div>
        <div class="form-group">
          <label for="pairs_text" class="form-label">Or Paste CSV Rows</label>
          <textarea id="pairs_text" name="pairs_text" class="form-control" placeholder="job_id,candidate_user_id,relevance_label,notes,labeled_by"></textarea>
        </div>
        <div>
          <button type="submit" class="btn btn-primary" data-loading-text="Importing...">Import Evaluation Pairs</button>
        </div>
      </form>
    </section>

    <section class="card">
      <h2 style="margin-top:0;">2. Import ESCO / O*NET Skill Taxonomy CSV ({{ taxonomy_count }} edges stored)</h2>
      <p style="color:var(--text-muted);">
        Required header: <code>source_skill,target_skill,relation_type,similarity_weight,source_standard</code>
      </p>
      <form method="post" action="{{ url_for('matching.import_taxonomy') }}" enctype="multipart/form-data" class="form-grid" data-loading-form>
        <input type="hidden" name="_csrf_token" value="{{ csrf_token }}">
        <div class="form-group">
          <label for="taxonomy_csv" class="form-label">Upload ESCO/O*NET CSV File</label>
          <input id="taxonomy_csv" name="taxonomy_csv" type="file" accept=".csv" class="form-control">
        </div>
        <div class="form-group">
          <label for="taxonomy_text" class="form-label">Or Paste CSV Rows</label>
          <textarea id="taxonomy_text" name="taxonomy_text" class="form-control" placeholder="source_skill,target_skill,relation_type,similarity_weight,source_standard"></textarea>
        </div>
        <div>
          <button type="submit" class="btn btn-amber" data-loading-text="Importing...">Import Taxonomy Relations</button>
        </div>
      </form>
    </section>
  </div>
</div>
{% endblock %}
              {% endfor %}
            </tbody>
          </table>
        </div>
      {% endif %}
    </section>

    <section class="card">
      <h2 style="margin-top:0;">1. Import Hand-Labelled Evaluation Pairs CSV ({{ pair_count }} stored)</h2>
      <p style="color:var(--text-muted);">
        Required header: <code>job_id,candidate_user_id,relevance_label,notes,labeled_by</code> where <code>relevance_label</code> is <code>0</code> (not relevant), <code>1</code> (partial fit), or <code>2</code> (strong fit).
      </p>
      <form method="post" action="{{ url_for('matching.import_pairs') }}" enctype="multipart/form-data" class="form-grid" data-loading-form>
        <input type="hidden" name="_csrf_token" value="{{ csrf_token }}">
        <div class="form-group">
          <label for="pairs_csv" class="form-label">Upload Team CSV File</label>
          <input id="pairs_csv" name="pairs_csv" type="file" accept=".csv" class="form-control">
        </div>
        <div class="form-group">
          <label for="pairs_text" class="form-label">Or Paste CSV Rows</label>
          <textarea id="pairs_text" name="pairs_text" class="form-control" placeholder="job_id,candidate_user_id,relevance_label,notes,labeled_by"></textarea>
        </div>
        <div>
          <button type="submit" class="btn btn-primary" data-loading-text="Importing...">Import Evaluation Pairs</button>
        </div>
      </form>
    </section>

    <section class="card">
      <h2 style="margin-top:0;">2. Import ESCO / O*NET Skill Taxonomy CSV ({{ taxonomy_count }} edges stored)</h2>
      <p style="color:var(--text-muted);">
        Required header: <code>source_skill,target_skill,relation_type,similarity_weight,source_standard</code>
      </p>
      <form method="post" action="{{ url_for('matching.import_taxonomy') }}" enctype="multipart/form-data" class="form-grid" data-loading-form>
        <input type="hidden" name="_csrf_token" value="{{ csrf_token }}">
        <div class="form-group">
          <label for="taxonomy_csv" class="form-label">Upload ESCO/O*NET CSV File</label>
          <input id="taxonomy_csv" name="taxonomy_csv" type="file" accept=".csv" class="form-control">
        </div>
        <div class="form-group">
          <label for="taxonomy_text" class="form-label">Or Paste CSV Rows</label>
          <textarea id="taxonomy_text" name="taxonomy_text" class="form-control" placeholder="source_skill,target_skill,relation_type,similarity_weight,source_standard"></textarea>
        </div>
        <div>
          <button type="submit" class="btn btn-amber" data-loading-text="Importing...">Import Taxonomy Relations</button>
        </div>
      </form>
    </section>