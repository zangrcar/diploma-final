package security.service;

import edu.fudan.common.util.Response;
import org.springframework.http.HttpHeaders;
import security.entity.*;

import java.util.List;

/**
 * @author fdse
 */
public interface SecurityService {

    Response<List<SecurityConfig>> findAllSecurityConfig(HttpHeaders headers);

    Response<SecurityConfig> addNewSecurityConfig(SecurityConfig info, HttpHeaders headers);

    Response<SecurityConfig> modifySecurityConfig(SecurityConfig info, HttpHeaders headers);

    Response<String> deleteSecurityConfig(String id, HttpHeaders headers);

    Response<String> check(String accountId, HttpHeaders headers);

}
