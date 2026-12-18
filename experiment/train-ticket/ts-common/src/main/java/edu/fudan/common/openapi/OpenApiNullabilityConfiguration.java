package edu.fudan.common.openapi;

import io.swagger.v3.core.converter.AnnotatedType;
import io.swagger.v3.oas.models.media.ComposedSchema;
import io.swagger.v3.oas.models.media.Schema;
import org.springdoc.core.customizers.PropertyCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.lang.annotation.Annotation;
import java.util.Collections;

/**
 * swagger-core drops {@code nullable} on properties rendered as {@code $ref}.
 * For fields annotated with {@code @Schema(nullable = true)} this customizer emits the
 * OpenAPI 3.0 idiom {@code allOf: [$ref], nullable: true} so generated contracts match
 * runtime JSON (for example {@code Response.data == null}).
 */
@Configuration
public class OpenApiNullabilityConfiguration {

    @Bean
    public PropertyCustomizer nullableRefPropertyCustomizer() {
        return (Schema property, AnnotatedType type) -> {
            if (property == null || property.get$ref() == null || !declaredNullable(type)) {
                return property;
            }
            ComposedSchema wrapped = new ComposedSchema();
            wrapped.setAllOf(Collections.singletonList(new Schema<>().$ref(property.get$ref())));
            wrapped.setNullable(Boolean.TRUE);
            return wrapped;
        };
    }

    private static boolean declaredNullable(AnnotatedType type) {
        if (type == null || type.getCtxAnnotations() == null) {
            return false;
        }
        for (Annotation annotation : type.getCtxAnnotations()) {
            if (annotation instanceof io.swagger.v3.oas.annotations.media.Schema
                    && ((io.swagger.v3.oas.annotations.media.Schema) annotation).nullable()) {
                return true;
            }
        }
        return false;
    }
}
