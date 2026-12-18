package user.dto;

import lombok.*;

import java.util.UUID;

/**
 * @author fdse
 */
@Data
@Builder
@AllArgsConstructor
@NoArgsConstructor
@ToString
@io.swagger.v3.oas.annotations.media.Schema(description = "User registration or update request")
public class UserDto {

    private UUID userId;
    
    private String userName;

    private String password;

    private int gender;

    private int documentType;

    private String documentNum;

    private String email;
}
