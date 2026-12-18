package edu.fudan.common.util;

import io.swagger.v3.oas.annotations.media.Schema;
import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.ToString;

/**
 * @author fdse
 */
@Data
@AllArgsConstructor
@NoArgsConstructor
@ToString
public class Response<T> {

    /**
     * 1 true, 0 false
     */
    @Schema(nullable = true, description = "1 = success, 0 = application failure; null in Hystrix fallback envelopes")
    Integer status;

    @Schema(nullable = true)
    String msg;
    @Schema(nullable = true)
    T data;
}
