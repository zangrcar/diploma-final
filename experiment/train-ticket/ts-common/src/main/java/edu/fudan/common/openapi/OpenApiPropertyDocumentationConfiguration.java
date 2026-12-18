package edu.fudan.common.openapi;

import io.swagger.v3.core.converter.AnnotatedType;
import io.swagger.v3.oas.models.media.IntegerSchema;
import io.swagger.v3.oas.models.media.Schema;
import org.springdoc.core.customizers.OpenApiCustomiser;
import org.springdoc.core.customizers.PropertyCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.lang.annotation.Annotation;

/**
 * Generator corrections for property schemas (documentation only):
 * 1. swagger-core renders @Size(min = n) without an explicit max as maxLength = Integer.MAX_VALUE (it applies the
 *    Bean Validation annotations after property customizers run); that bound is not a restriction, so it is removed
 *    from the generated component schemas and @Size(min = 1) is documented as minLength 1 only.
 * 3. nullable metadata propagated from Response.data onto components and list elements is corrected (see
 *    generatorNullabilityCustomiser).
 * 2. java.util.Date is rendered by a fixed, shared integer/int64 schema (technical layer), which drops field-level
 *    {@code @Schema(description)}; for such properties a copy carrying the description is returned (DC-09).
 */
@Configuration
public class OpenApiPropertyDocumentationConfiguration {

    @Bean
    public PropertyCustomizer sizeAndDatePropertyCustomizer() {
        return (Schema property, AnnotatedType type) -> {
            if (property == null) {
                return null;
            }
            if (property instanceof IntegerSchema && property.get$ref() == null && "int64".equals(property.getFormat())
                    && isDate(type)) {
                String description = schemaDescription(type);
                if (description != null && !description.equals(property.getDescription())) {
                    IntegerSchema copy = new IntegerSchema();
                    copy.setFormat("int64");
                    copy.setDescription(description);
                    copy.setNullable(property.getNullable());
                    return copy;
                }
            }
            return property;
        };
    }

    @Bean
    public OpenApiCustomiser unboundedMaxLengthCustomiser() {
        return openApi -> {
            if (openApi.getComponents() != null && openApi.getComponents().getSchemas() != null) {
                openApi.getComponents().getSchemas().values().forEach(OpenApiPropertyDocumentationConfiguration::dropUnboundedMaxLength);
            }
        };
    }

    /**
     * Generator nullability corrections (documentation only; runtime, serialization and validation are unchanged).
     * swagger-core propagates the {@code @Schema(nullable = true)} of {@code Response.data} (a) onto the component it
     * first resolves through that property and (b) onto the elements of list-valued {@code data}. Source evidence
     * (baseline-v2-candidate/nullability-corrections.md):
     * 1. No model class declares class-level nullability; legitimate nullability is declared on properties. The
     *    component-level flag is therefore removed from every component schema (it also wrongly documented null request
     *    bodies, e.g. the PriceConfig DELETE body).
     * 2. Envelope {@code data} (Response and its subclasses: status, msg, data) stays nullable: a plain {@code $ref} is
     *    re-emitted as {@code allOf: [$ref], nullable: true}, the form used for every other envelope.
     * 3. Elements of envelope lists are never null: object lists come from repository results or newly constructed
     *    objects; the only scalar list (station POST /stations/idlist and /namelist) holds ids, "Not Exist" or names
     *    read back from MongoDB (Spring Data does not persist null fields and the Station no-arg constructor sets
     *    name = ""). Element-level nullable is removed, recursively for nested lists.
     * Nested properties that can legitimately be null declare it in source with {@code @Schema(nullable = true)}.
     */
    @Bean
    public OpenApiCustomiser generatorNullabilityCustomiser() {
        return openApi -> {
            if (openApi.getComponents() == null || openApi.getComponents().getSchemas() == null) {
                return;
            }
            for (Schema component : openApi.getComponents().getSchemas().values()) {
                if (Boolean.TRUE.equals(component.getNullable())) {
                    component.setNullable(null);
                }
            }
            for (Schema component : openApi.getComponents().getSchemas().values()) {
                java.util.Map<String, Schema> props = component.getProperties();
                if (props == null || props.size() != 3 || !props.containsKey("status") || !props.containsKey("msg") || !props.containsKey("data")) {
                    continue;
                }
                Schema data = props.get("data");
                if (data.get$ref() != null) {
                    io.swagger.v3.oas.models.media.ComposedSchema wrapped = new io.swagger.v3.oas.models.media.ComposedSchema();
                    wrapped.setAllOf(java.util.Collections.singletonList(new Schema<>().$ref(data.get$ref())));
                    wrapped.setNullable(Boolean.TRUE);
                    props.put("data", wrapped);
                } else if (data instanceof io.swagger.v3.oas.models.media.ArraySchema) {
                    io.swagger.v3.oas.models.media.ArraySchema array = (io.swagger.v3.oas.models.media.ArraySchema) data;
                    array.setItems(nonNullElement(array.getItems()));
                }
            }
        };
    }

    private static Schema nonNullElement(Schema item) {
        if (item == null) {
            return null;
        }
        if (item instanceof io.swagger.v3.oas.models.media.ComposedSchema) {
            io.swagger.v3.oas.models.media.ComposedSchema c = (io.swagger.v3.oas.models.media.ComposedSchema) item;
            if (Boolean.TRUE.equals(c.getNullable()) && c.getAllOf() != null && c.getAllOf().size() == 1
                    && c.getAllOf().get(0).get$ref() != null && c.getAnyOf() == null && c.getOneOf() == null) {
                return new Schema<>().$ref(c.getAllOf().get(0).get$ref());
            }
            return item;
        }
        if (item instanceof io.swagger.v3.oas.models.media.ArraySchema) {
            item.setNullable(null);
            ((io.swagger.v3.oas.models.media.ArraySchema) item).setItems(nonNullElement(((io.swagger.v3.oas.models.media.ArraySchema) item).getItems()));
            return item;
        }
        item.setNullable(null);
        return item;
    }

    @SuppressWarnings("unchecked")
    private static void dropUnboundedMaxLength(Schema schema) {
        if (schema == null) {
            return;
        }
        if (schema.getMaxLength() != null && schema.getMaxLength() == Integer.MAX_VALUE) {
            schema.setMaxLength(null);
        }
        if (schema.getProperties() != null) {
            ((java.util.Map<String, Schema>) schema.getProperties()).values().forEach(OpenApiPropertyDocumentationConfiguration::dropUnboundedMaxLength);
        }
        if (schema instanceof io.swagger.v3.oas.models.media.ArraySchema) {
            dropUnboundedMaxLength(((io.swagger.v3.oas.models.media.ArraySchema) schema).getItems());
        }
    }

    private static boolean isDate(AnnotatedType type) {
        if (type == null || type.getType() == null) {
            return false;
        }
        java.lang.reflect.Type t = type.getType();
        if (t instanceof com.fasterxml.jackson.databind.JavaType) {
            return java.util.Date.class.isAssignableFrom(((com.fasterxml.jackson.databind.JavaType) t).getRawClass());
        }
        return t instanceof Class && java.util.Date.class.isAssignableFrom((Class<?>) t);
    }

    private static String schemaDescription(AnnotatedType type) {
        if (type.getCtxAnnotations() == null) {
            return null;
        }
        for (Annotation annotation : type.getCtxAnnotations()) {
            if (annotation instanceof io.swagger.v3.oas.annotations.media.Schema) {
                String d = ((io.swagger.v3.oas.annotations.media.Schema) annotation).description();
                if (d != null && !d.isEmpty()) {
                    return d;
                }
            }
        }
        return null;
    }
}
