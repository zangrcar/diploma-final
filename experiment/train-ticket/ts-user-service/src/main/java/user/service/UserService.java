package user.service;

import edu.fudan.common.util.Response;
import org.springframework.http.HttpHeaders;
import user.dto.UserDto;
import user.entity.User;

import java.util.List;
import java.util.UUID;

/**
 * @author fdse
 */
public interface UserService {
    Response<User> saveUser(UserDto user, HttpHeaders headers);

    Response<List<User>> getAllUsers(HttpHeaders headers);

    Response<User> findByUserName(String userName, HttpHeaders headers);
    Response<User> findByUserId(String userId, HttpHeaders headers);


    Response<Void> deleteUser(UUID userId, HttpHeaders headers);

    Response<User> updateUser(UserDto user, HttpHeaders headers);
}
