"""PostgreSQL scope and JSON structure constraints."""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("imports", "0001_initial")]

    operations = [
        migrations.RunSQL(
            sql="ALTER TABLE imports_importtemplateversion ADD CONSTRAINT imp_scope_fk_1 FOREIGN KEY (template_id, content_type_id, scope, organization_id) REFERENCES imports_importtemplate (id, content_type_id, scope, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE imports_importtemplateversion DROP CONSTRAINT imp_scope_fk_1",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importtemplatefield ADD CONSTRAINT imp_scope_fk_2 FOREIGN KEY (template_version_id, organization_id) REFERENCES imports_importtemplateversion (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE imports_importtemplatefield DROP CONSTRAINT imp_scope_fk_2",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importjob ADD CONSTRAINT imp_scope_fk_3 FOREIGN KEY (store_id, organization_id) REFERENCES organizations_store (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE imports_importjob DROP CONSTRAINT imp_scope_fk_3",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importjob ADD CONSTRAINT imp_scope_fk_4 FOREIGN KEY (template_version_id, content_type_id, scope, organization_id) REFERENCES imports_importtemplateversion (id, content_type_id, scope, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE imports_importjob DROP CONSTRAINT imp_scope_fk_4",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importcommit ADD CONSTRAINT imp_scope_fk_5 FOREIGN KEY (import_job_id, organization_id) REFERENCES imports_importjob (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE imports_importcommit DROP CONSTRAINT imp_scope_fk_5",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importrow ADD CONSTRAINT imp_scope_fk_6 FOREIGN KEY (import_job_id, template_version_id, content_type_id, organization_id) REFERENCES imports_importjob (id, template_version_id, content_type_id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE imports_importrow DROP CONSTRAINT imp_scope_fk_6",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importrow ADD CONSTRAINT imp_scope_fk_7 FOREIGN KEY (template_version_id, content_type_id, organization_id) REFERENCES imports_importtemplateversion (id, content_type_id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE imports_importrow DROP CONSTRAINT imp_scope_fk_7",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importrow ADD CONSTRAINT imp_scope_fk_8 FOREIGN KEY (applied_commit_id, import_job_id, organization_id) REFERENCES imports_importcommit (id, import_job_id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE imports_importrow DROP CONSTRAINT imp_scope_fk_8",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importfieldreview ADD CONSTRAINT imp_scope_fk_9 FOREIGN KEY (import_row_id, template_version_id, organization_id) REFERENCES imports_importrow (id, template_version_id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE imports_importfieldreview DROP CONSTRAINT imp_scope_fk_9",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importfieldreview ADD CONSTRAINT imp_scope_fk_10 FOREIGN KEY (template_version_id, organization_id) REFERENCES imports_importtemplateversion (id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE imports_importfieldreview DROP CONSTRAINT imp_scope_fk_10",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importfieldreview ADD CONSTRAINT imp_scope_fk_11 FOREIGN KEY (template_field_id, template_version_id, organization_id) REFERENCES imports_importtemplatefield (id, template_version_id, organization_id) ON DELETE RESTRICT ON UPDATE RESTRICT",
            reverse_sql="ALTER TABLE imports_importfieldreview DROP CONSTRAINT imp_scope_fk_11",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importtemplateversion ADD CONSTRAINT imp_json_importtemplateversion_matching_fields CHECK (jsonb_typeof(matching_fields) = 'array')",
            reverse_sql="ALTER TABLE imports_importtemplateversion DROP CONSTRAINT imp_json_importtemplateversion_matching_fields",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importtemplateversion ADD CONSTRAINT imp_json_importtemplateversion_configuration CHECK (jsonb_typeof(configuration) = 'object')",
            reverse_sql="ALTER TABLE imports_importtemplateversion DROP CONSTRAINT imp_json_importtemplateversion_configuration",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importtemplatefield ADD CONSTRAINT imp_json_importtemplatefield_validation_rules CHECK (jsonb_typeof(validation_rules) = 'object')",
            reverse_sql="ALTER TABLE imports_importtemplatefield DROP CONSTRAINT imp_json_importtemplatefield_validation_rules",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importtemplatefield ADD CONSTRAINT imp_json_importtemplatefield_normalization_rules CHECK (jsonb_typeof(normalization_rules) = 'object')",
            reverse_sql="ALTER TABLE imports_importtemplatefield DROP CONSTRAINT imp_json_importtemplatefield_normalization_rules",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importtemplatefield ADD CONSTRAINT imp_json_importtemplatefield_relation_lookup_fields CHECK (jsonb_typeof(relation_lookup_fields) = 'array')",
            reverse_sql="ALTER TABLE imports_importtemplatefield DROP CONSTRAINT imp_json_importtemplatefield_relation_lookup_fields",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importjob ADD CONSTRAINT imp_json_importjob_error_details CHECK (jsonb_typeof(error_details) = 'object')",
            reverse_sql="ALTER TABLE imports_importjob DROP CONSTRAINT imp_json_importjob_error_details",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importcommit ADD CONSTRAINT imp_json_importcommit_selected_rows CHECK (jsonb_typeof(selected_rows) = 'array')",
            reverse_sql="ALTER TABLE imports_importcommit DROP CONSTRAINT imp_json_importcommit_selected_rows",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importcommit ADD CONSTRAINT imp_json_importcommit_requested_revisions CHECK (jsonb_typeof(requested_revisions) = 'object')",
            reverse_sql="ALTER TABLE imports_importcommit DROP CONSTRAINT imp_json_importcommit_requested_revisions",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importcommit ADD CONSTRAINT imp_json_importcommit_result_data CHECK (jsonb_typeof(result_data) = 'object')",
            reverse_sql="ALTER TABLE imports_importcommit DROP CONSTRAINT imp_json_importcommit_result_data",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importcommit ADD CONSTRAINT imp_json_importcommit_error_details CHECK (jsonb_typeof(error_details) = 'object')",
            reverse_sql="ALTER TABLE imports_importcommit DROP CONSTRAINT imp_json_importcommit_error_details",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importrow ADD CONSTRAINT imp_json_importrow_raw_data CHECK (jsonb_typeof(raw_data) = 'object')",
            reverse_sql="ALTER TABLE imports_importrow DROP CONSTRAINT imp_json_importrow_raw_data",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importrow ADD CONSTRAINT imp_json_importrow_cleaned_data CHECK (jsonb_typeof(cleaned_data) = 'object')",
            reverse_sql="ALTER TABLE imports_importrow DROP CONSTRAINT imp_json_importrow_cleaned_data",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importrow ADD CONSTRAINT imp_json_importrow_matching_data CHECK (jsonb_typeof(matching_data) = 'object')",
            reverse_sql="ALTER TABLE imports_importrow DROP CONSTRAINT imp_json_importrow_matching_data",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importrow ADD CONSTRAINT imp_json_importrow_existing_data CHECK (jsonb_typeof(existing_data) = 'object')",
            reverse_sql="ALTER TABLE imports_importrow DROP CONSTRAINT imp_json_importrow_existing_data",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importrow ADD CONSTRAINT imp_json_importrow_created_data CHECK (jsonb_typeof(created_data) = 'object')",
            reverse_sql="ALTER TABLE imports_importrow DROP CONSTRAINT imp_json_importrow_created_data",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importrow ADD CONSTRAINT imp_json_importrow_modified_data CHECK (jsonb_typeof(modified_data) = 'object')",
            reverse_sql="ALTER TABLE imports_importrow DROP CONSTRAINT imp_json_importrow_modified_data",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importrow ADD CONSTRAINT imp_json_importrow_validation_errors CHECK (jsonb_typeof(validation_errors) = 'object')",
            reverse_sql="ALTER TABLE imports_importrow DROP CONSTRAINT imp_json_importrow_validation_errors",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importrow ADD CONSTRAINT imp_json_importrow_applied_data CHECK (jsonb_typeof(applied_data) = 'object')",
            reverse_sql="ALTER TABLE imports_importrow DROP CONSTRAINT imp_json_importrow_applied_data",
        ),
        migrations.RunSQL(
            sql="ALTER TABLE imports_importfieldreview ADD CONSTRAINT imp_json_importfieldreview_validation_errors CHECK (jsonb_typeof(validation_errors) = 'object')",
            reverse_sql="ALTER TABLE imports_importfieldreview DROP CONSTRAINT imp_json_importfieldreview_validation_errors",
        ),
    ]
