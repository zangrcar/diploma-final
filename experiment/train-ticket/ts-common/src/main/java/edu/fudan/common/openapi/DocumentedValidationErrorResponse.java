package edu.fudan.common.openapi;

import java.lang.annotation.Documented;
import java.lang.annotation.ElementType;
import java.lang.annotation.Retention;
import java.lang.annotation.RetentionPolicy;
import java.lang.annotation.Target;

/**
 * Marks a controller method whose request body is validated (@Valid). OpenApiValidationErrorConfiguration documents
 * the HTTP 400 response produced by the unchanged Spring Boot error handling for such methods (D6). A method-level
 * swagger @ApiResponse is not used because springdoc 1.8 then omits the generated 200 response.
 */
@Documented
@Target(ElementType.METHOD)
@Retention(RetentionPolicy.RUNTIME)
public @interface DocumentedValidationErrorResponse {
}
