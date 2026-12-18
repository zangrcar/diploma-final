package edu.fudan.common.openapi;

import edu.fudan.common.util.ValidationErrorResponse;
import io.swagger.v3.core.converter.AnnotatedType;
import io.swagger.v3.core.converter.ModelConverters;
import io.swagger.v3.oas.models.Components;
import io.swagger.v3.oas.models.Operation;
import io.swagger.v3.oas.models.PathItem;
import io.swagger.v3.oas.models.media.Content;
import io.swagger.v3.oas.models.media.MediaType;
import io.swagger.v3.oas.models.media.Schema;
import io.swagger.v3.oas.models.responses.ApiResponse;
import io.swagger.v3.oas.models.responses.ApiResponses;
import org.springdoc.core.customizers.OpenApiCustomiser;
import org.springdoc.core.customizers.OperationCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.util.Map;

/**
 * Documents the HTTP 400 response of request-validated operations (D6) at generation time:
 * adds a "400" response referencing ValidationErrorResponse to operations marked with
 * {@link DocumentedValidationErrorResponse} and registers that schema only in documents that use it.
 * Runtime behaviour (exception handling, status codes, bodies) is not changed.
 */
@Configuration
public class OpenApiValidationErrorConfiguration {

    static final String SCHEMA = "ValidationErrorResponse";
    static final String DESCRIPTION = "Request rejected before the operation runs: Bean Validation failure (with errors[]) "
            + "or unreadable/mistyped JSON body (without errors[]). Spring Boot default error body; nothing is persisted.";

    @Bean
    public OperationCustomizer validationErrorResponseCustomizer() {
        return (Operation operation, org.springframework.web.method.HandlerMethod handlerMethod) -> {
            if (handlerMethod != null && handlerMethod.hasMethodAnnotation(DocumentedValidationErrorResponse.class)) {
                ApiResponses responses = operation.getResponses();
                if (responses == null) {
                    responses = new ApiResponses();
                    operation.setResponses(responses);
                }
                responses.addApiResponse("400", new ApiResponse().description(DESCRIPTION).content(new Content()
                        .addMediaType("application/json", new MediaType().schema(new Schema<>().$ref("#/components/schemas/" + SCHEMA)))));
            }
            return operation;
        };
    }

    @Bean
    public OpenApiCustomiser validationErrorSchemaCustomiser() {
        return openApi -> {
            boolean used = openApi.getPaths() != null && openApi.getPaths().values().stream()
                    .flatMap((PathItem p) -> p.readOperations().stream())
                    .anyMatch(o -> o.getResponses() != null && o.getResponses().containsKey("400"));
            if (!used) {
                return;
            }
            Map<String, Schema> schemas = ModelConverters.getInstance().readAll(new AnnotatedType(ValidationErrorResponse.class));
            if (openApi.getComponents() == null) {
                openApi.setComponents(new Components());
            }
            schemas.forEach((name, schema) -> openApi.getComponents().addSchemas(name, schema));
        };
    }
}
