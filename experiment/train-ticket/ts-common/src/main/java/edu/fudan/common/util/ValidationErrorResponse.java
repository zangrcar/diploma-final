package edu.fudan.common.util;

import io.swagger.v3.oas.annotations.media.ArraySchema;
import io.swagger.v3.oas.annotations.media.Schema;
import lombok.Data;

import java.util.List;

/**
 * Documentation-only model of the HTTP 400 body produced by the unchanged Spring Boot 1.5 error handling
 * (BasicErrorController / DefaultErrorAttributes) for request validation and binding failures.
 * It is referenced only from @ApiResponse annotations and never instantiated by the services.
 */
@Data
@Schema(name = "ValidationErrorResponse", description = "Spring Boot default error body returned with HTTP 400")
public class ValidationErrorResponse {
    @Schema(requiredMode = Schema.RequiredMode.REQUIRED, description = "Epoch milliseconds")
    private Long timestamp;
    @Schema(requiredMode = Schema.RequiredMode.REQUIRED, example = "400")
    private Integer status;
    @Schema(requiredMode = Schema.RequiredMode.REQUIRED, example = "Bad Request")
    private String error;
    @Schema(requiredMode = Schema.RequiredMode.REQUIRED, description = "Fully qualified exception class, e.g. org.springframework.web.bind.MethodArgumentNotValidException or org.springframework.http.converter.HttpMessageNotReadableException")
    private String exception;
    @Schema(requiredMode = Schema.RequiredMode.REQUIRED)
    private String message;
    @Schema(requiredMode = Schema.RequiredMode.REQUIRED, description = "Request path")
    private String path;
    @ArraySchema(arraySchema = @Schema(description = "Present only for Bean Validation failures (MethodArgumentNotValidException)"))
    private List<FieldErrorDetail> errors;

    @Data
    @Schema(name = "ValidationFieldError", description = "Serialized org.springframework.validation.FieldError")
    public static class FieldErrorDetail {
        private List<String> codes;
        private List<Object> arguments;
        private String defaultMessage;
        private String objectName;
        private String field;
        @Schema(nullable = true, description = "Rejected value (any JSON type)")
        private Object rejectedValue;
        private Boolean bindingFailure;
        private String code;
    }
}
